package ai.civiclens.processor;

import ai.civiclens.jobs.JobService;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;
import org.springframework.jdbc.core.JdbcTemplate;

import java.time.Duration;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;

/** Bridges durable PostgreSQL claims to the private asynchronous Python processor. */
@Component
public class ProcessorExecutionCoordinator {
    private static final Logger log = LoggerFactory.getLogger(ProcessorExecutionCoordinator.class);
    private static final String WORKER = "civiclens-backend-dispatcher";
    private final JobService jobs;
    private final ProcessorClient processor;
    private final ProcessorServiceTokenProvider tokens;
    private final ResultPersistenceService results;
    private final ObjectMapper mapper;
    private final long pollIntervalMs;
    private final List<DomainResultMapper> domainMappers;
    private final JdbcTemplate jdbc;

    public ProcessorExecutionCoordinator(JobService jobs, ProcessorClient processor,
            ProcessorServiceTokenProvider tokens, ResultPersistenceService results,
            ObjectMapper mapper, List<DomainResultMapper> domainMappers, JdbcTemplate jdbc,
            @Value("${civiclens.processor.poll-interval-ms:300}") long pollIntervalMs) {
        this.jobs=jobs; this.processor=processor; this.tokens=tokens; this.results=results; this.mapper=mapper;
        this.domainMappers=domainMappers; this.jdbc=jdbc; this.pollIntervalMs=pollIntervalMs;
    }

    @Scheduled(fixedDelayString="${civiclens.jobs.dispatch-interval-ms:1000}")
    public void dispatchOne() {
        JobService.ClaimedJob claimed;
        try { claimed=jobs.claim(WORKER); }
        catch (RuntimeException ex) { log.warn("Job claim failed; next scheduler pass will retry", ex); return; }
        if (claimed == null) return;
        execute(claimed);
    }

    private void execute(JobService.ClaimedJob job) {
        try {
            Map<String,Object> input=mapper.readValue(job.input(), mapper.getTypeFactory().constructMapType(Map.class,String.class,Object.class));
            @SuppressWarnings("unchecked") Map<String,Object> parameters = input.get("parameters") instanceof Map<?,?> p ? (Map<String,Object>)p : Map.of();
            parameters = new java.util.HashMap<>(parameters);
            if (List.of("water","flood","heat","atmosphere","roads","sanitation","development").contains(job.domain())) {
                Map<String,Object> trustedArea=jdbc.queryForObject("select ST_AsGeoJSON(a.boundary),ST_XMin(Box3D(a.boundary)),ST_YMin(Box3D(a.boundary)),ST_XMax(Box3D(a.boundary)),ST_YMax(Box3D(a.boundary)) from core.analysis_job j join core.area_of_interest a on a.id=j.area_id where j.id=?",
                        (rs,row)->Map.of("geometry",readGeometry(rs.getString(1)),"bbox",List.of(rs.getDouble(2),rs.getDouble(3),rs.getDouble(4),rs.getDouble(5))),job.id());
                parameters.put("geometry",trustedArea.get("geometry")); parameters.put("bbox",trustedArea.get("bbox"));
                parameters.put("aoiGeometry",trustedArea.get("geometry")); parameters.put("aoiGeoJson",trustedArea.get("geometry"));
            }
            boolean diagnostic="smoke".equals(job.domain());
            String processorDomain=diagnostic?"smoke":job.domain();
            String operation=diagnostic?"diagnostic":job.operation();
            var request=new ProcessorClient.ExecutionRequest(job.executionId(),job.id(),processorDomain,operation,"1.0",
                    List.of(),List.of(),parameters,job.deadlineAt(),job.correlationId());
            String token=tokens.accessToken();
            var accepted=processor.submit(request,token);
            if (accepted==null || !job.executionId().equals(accepted.executionId())
                    || !job.correlationId().equals(accepted.correlationId()))
                throw new IllegalStateException("Processor accepted a mismatched execution identifier");
            while (job.deadlineAt().isAfter(java.time.Instant.now())) {
                var response=processor.result(job.executionId().toString(),token);
                if (response==null) throw new IllegalStateException("Processor result response is empty");
                if (!job.executionId().equals(response.executionId()) || !job.id().equals(response.jobId())
                        || !job.correlationId().equals(response.correlationId()))
                    throw new IllegalStateException("Processor result identity does not match the claimed execution");
                if ("SUCCEEDED".equals(response.state())) { persist(job,response); return; }
                if ("FAILED".equals(response.state())) {
                    var error=response.error();
                    jobs.fail(job.id(),job.executionId(),WORKER,
                            error==null?"PROCESSING_FAILED":safeCode(error.code()),error!=null&&error.retryable());
                    return;
                }
                if ("CANCELLED".equals(response.state())) {
                    jobs.fail(job.id(),job.executionId(),WORKER,"PROCESSOR_CANCELLED",false); return;
                }
                Thread.sleep(pollIntervalMs);
            }
            jobs.fail(job.id(),job.executionId(),WORKER,"PROCESSOR_DEADLINE_EXCEEDED",true);
        } catch (InterruptedException ex) {
            Thread.currentThread().interrupt(); failSafely(job,"PROCESSOR_INTERRUPTED",true);
        } catch (Exception ex) {
            log.warn("Processor execution failed for job {} execution {}",job.id(),job.executionId(),ex);
            failSafely(job,"PROCESSOR_UNAVAILABLE",true);
        }
    }

    private void persist(JobService.ClaimedJob job,ProcessorClient.ExecutionResult response) throws Exception {
        var outputArtifacts=response.outputArtifacts()==null?List.<ProcessorClient.ProcessorArtifact>of():response.outputArtifacts();
        List<ProcessorResultController.Artifact> artifacts=new ArrayList<>();
        for (var artifact:outputArtifacts) {
            if (artifact.key()==null) throw new IllegalArgumentException("Processor artifact key is missing");
            String name=artifact.key().substring(artifact.key().lastIndexOf('/')+1);
            artifacts.add(new ProcessorResultController.Artifact(artifact.key(),artifact.sha256(),artifact.byteSize(),artifact.mediaType(),name));
        }
        if ("smoke".equals(job.domain())) {
            List<ProcessorResultController.Evidence> evidence=ResultMappingSupport.artifactEvidence(artifacts,"diagnostic-output:",mapper);
            var finding=new ProcessorResultController.Finding("foundation_diagnostic","exploratory",null,
                    ResultMappingSupport.json(mapper,response.result()),0.0,"{\"scientificAnalysis\":false,\"scope\":\"diagnostic-only\"}",
                    "foundation.processor-diagnostic","1.0",evidence);
            results.persist(job.id(),new ProcessorResultController.Result(job.executionId(),WORKER,
                    ResultMappingSupport.json(mapper,Map.of("diagnosticOnly",true,"result",response.result())),artifacts,List.of(finding)));
            return;
        }
        DomainResultMapper domainMapper=domainMappers.stream().filter(candidate->candidate.supports(job.domain())).findFirst()
                .orElseThrow(()->new IllegalStateException("No result mapper registered for processor domain"));
        var mapped=domainMapper.map(job.executionId(),WORKER,response.result()==null?Map.of():response.result(),artifacts,mapper);
        results.persist(job.id(),mapped);
    }

    private void failSafely(JobService.ClaimedJob job,String code,boolean retryable) {
        try { jobs.fail(job.id(),job.executionId(),WORKER,code,retryable); }
        catch (RuntimeException ex) { log.info("Job {} was already finalized or recovered",job.id()); }
    }
    private Object readGeometry(String value) {
        try { return mapper.readValue(value,Object.class); }
        catch (Exception ex) { throw new IllegalStateException("Stored AOI geometry is invalid",ex); }
    }
    private String safeCode(String code) { return code!=null&&code.matches("[A-Z0-9_]{1,80}")?code:"PROCESSING_FAILED"; }
}
