package ai.civiclens.processor;

import ai.civiclens.jobs.JobService;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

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

    public ProcessorExecutionCoordinator(JobService jobs, ProcessorClient processor,
            ProcessorServiceTokenProvider tokens, ResultPersistenceService results,
            ObjectMapper mapper, @Value("${civiclens.processor.poll-interval-ms:300}") long pollIntervalMs) {
        this.jobs=jobs; this.processor=processor; this.tokens=tokens; this.results=results; this.mapper=mapper; this.pollIntervalMs=pollIntervalMs;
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
        List<ProcessorResultController.Evidence> evidence=new ArrayList<>();
        for (var artifact:outputArtifacts) {
            if (artifact.key()==null) throw new IllegalArgumentException("Processor artifact key is missing");
            String name=artifact.key().substring(artifact.key().lastIndexOf('/')+1);
            artifacts.add(new ProcessorResultController.Artifact(artifact.key(),artifact.sha256(),artifact.byteSize(),artifact.mediaType(),name));
            evidence.add(new ProcessorResultController.Evidence(artifact.key(),null,null,null,null,null,
                    "diagnostic-output",artifact.sha256(),"{\"diagnosticOnly\":true}"));
        }
        List<ProcessorResultController.Finding> findings=List.of();
        if (!evidence.isEmpty()) {
            String properties=mapper.writeValueAsString(response.result()==null?Map.of():response.result());
            findings=List.of(new ProcessorResultController.Finding("foundation_diagnostic","exploratory",null,
                    properties,0.0,"{\"scientificAnalysis\":false,\"scope\":\"diagnostic-only\"}",
                    "foundation.processor-diagnostic","1.0",evidence));
        }
        Map<String,Object> runtime=Map.of("diagnosticOnly",true,"processorState",response.state(),
                "executionId",response.executionId().toString(),"result",response.result()==null?Map.of():response.result());
        results.persist(job.id(),new ProcessorResultController.Result(job.executionId(),WORKER,
                mapper.writeValueAsString(runtime),artifacts,findings));
    }

    private void failSafely(JobService.ClaimedJob job,String code,boolean retryable) {
        try { jobs.fail(job.id(),job.executionId(),WORKER,code,retryable); }
        catch (RuntimeException ex) { log.info("Job {} was already finalized or recovered",job.id()); }
    }
    private String safeCode(String code) { return code!=null&&code.matches("[A-Z0-9_]{1,80}")?code:"PROCESSING_FAILED"; }
}
