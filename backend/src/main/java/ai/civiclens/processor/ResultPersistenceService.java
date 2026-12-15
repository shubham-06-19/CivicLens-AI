package ai.civiclens.processor;

import ai.civiclens.artifacts.ArtifactStore;
import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.io.InputStream;
import java.security.MessageDigest;
import java.time.OffsetDateTime;
import java.util.HexFormat;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/** Persists a processor callback as one fenced, idempotent database transaction. */
@Service
public class ResultPersistenceService {
    private final JdbcTemplate jdbc;
    private final ArtifactStore store;
    private final ObjectMapper mapper;
    private final List<DomainResultPersistenceHook> domainHooks;

    public ResultPersistenceService(JdbcTemplate jdbc, ArtifactStore store, ObjectMapper mapper,
            List<DomainResultPersistenceHook> domainHooks) {
        this.jdbc = jdbc; this.store = store; this.mapper = mapper; this.domainHooks = domainHooks;
    }

    @Transactional
    public void persist(UUID jobId, ProcessorResultController.Result result) {
        validateEnvelope(jobId, result);
        String payloadHash = sha256(writeJson(result));

        // Locking the job serializes duplicate deliveries against publication/cancellation.
        var job = jdbc.query("""
                select j.domain,j.state,j.lease_owner,j.lease_epoch,j.area_id,
                       e.id,e.worker_id,e.status,e.attempt,j.attempt
                  from core.analysis_job j
                  join core.analysis_execution e on e.job_id=j.id
                 where j.id=? and e.id=?
                 for update of j,e
                """, rs -> {
            if (!rs.next()) return null;
            return new LockedExecution(rs.getString(1), rs.getString(2), rs.getString(3),
                    rs.getLong(4), rs.getObject(5, UUID.class), rs.getObject(6, UUID.class),
                    rs.getString(7), rs.getString(8), rs.getInt(9), rs.getInt(10));
        }, jobId, result.executionId());
        if (job == null) throw new JobExecutionConflictException("Unknown or stale execution");

        var existing = jdbc.query("select payload_sha256 from core.processor_result where execution_id=?",
                (rs, row) -> rs.getString(1), result.executionId());
        if (!existing.isEmpty()) {
            if (existing.getFirst().equals(payloadHash)) return;
            throw new JobExecutionConflictException("Execution already completed with a different result");
        }

        if ("CANCEL_REQUESTED".equals(job.jobState())) {
            jdbc.update("insert into core.processor_result(execution_id,payload_sha256) values(?,?)", result.executionId(), payloadHash);
            jdbc.update("update core.analysis_execution set status='CANCELLED',finished_at=now() where id=? and status='RUNNING'", result.executionId());
            jdbc.update("update core.analysis_job set state='CANCELLED',lease_owner=null,lease_until=null,updated_at=now() where id=? and state='CANCEL_REQUESTED'", jobId);
            return;
        }

        if (!"RUNNING".equals(job.jobState()) || !"RUNNING".equals(job.executionStatus())
                || !result.workerId().equals(job.workerId())
                || !result.workerId().equals(job.leaseOwner())
                || job.executionAttempt() != job.jobAttempt()) {
            throw new JobExecutionConflictException("Execution is no longer active");
        }

        Map<String, UUID> artifactIds = persistArtifacts(jobId, job.domain(), result.artifacts());
        jdbc.update("insert into core.processor_result(execution_id,payload_sha256) values(?,?)",
                result.executionId(), payloadHash);
        persistFindings(jobId, job.domain(), result.findings(), artifactIds);
        for (var hook : domainHooks) if (hook.supports(job.domain())) hook.persist(jobId, result.resultJson());

        int executionUpdated = jdbc.update("""
                update core.analysis_execution set status='SUCCEEDED',finished_at=now(),runtime_metadata=?::jsonb
                 where id=? and job_id=? and worker_id=? and status='RUNNING' and attempt=?
                """, jsonObject(result.resultJson()), result.executionId(), jobId,
                result.workerId(), job.executionAttempt());
        int jobUpdated = jdbc.update("""
                update core.analysis_job set state='SUCCEEDED',progress=100,lease_owner=null,lease_until=null,
                       updated_at=now()
                 where id=? and state='RUNNING' and lease_owner=? and lease_epoch=? and attempt=?
                """, jobId, result.workerId(), job.leaseEpoch(), job.jobAttempt());
        if (executionUpdated != 1 || jobUpdated != 1)
            throw new JobExecutionConflictException("Execution lost its lease during result persistence");
        audit("processor.result.persisted", "analysis_job", jobId.toString(), result.workerId());
    }

    private Map<String, UUID> persistArtifacts(UUID jobId, String domain,
                                               List<ProcessorResultController.Artifact> artifacts) {
        java.util.Map<String, UUID> ids = new java.util.HashMap<>();
        for (var artifact : artifacts == null ? List.<ProcessorResultController.Artifact>of() : artifacts) {
            validateArtifact(artifact);
            verifyStoredArtifact(artifact);
            UUID id = jdbc.query("select id from core.artifact where storage_key=?",
                    rs -> rs.next() ? rs.getObject(1, UUID.class) : null, artifact.storageKey());
            if (id == null) {
                id = UUID.randomUUID();
                jdbc.update("""
                        insert into core.artifact(id,storage_key,sha256,byte_size,media_type,domain,created_by)
                        values(?,?,?,?,?,?,?)
                        """, id, artifact.storageKey(), artifact.sha256(), artifact.byteSize(),
                        artifact.mediaType(), domain, "processor");
            } else {
                var metadata = jdbc.queryForMap("select sha256,byte_size,media_type from core.artifact where id=?", id);
                if (!artifact.sha256().equals(((String) metadata.get("sha256")).trim())
                        || artifact.byteSize() != ((Number) metadata.get("byte_size")).longValue()
                        || !artifact.mediaType().equals(metadata.get("media_type")))
                    throw new IllegalArgumentException("Artifact metadata conflicts with stored reference");
            }
            jdbc.update("insert into core.analysis_job_artifact(job_id,artifact_id) values(?,?) on conflict do nothing", jobId, id);
            ids.put(artifact.storageKey(), id);
        }
        return ids;
    }

    private void verifyStoredArtifact(ProcessorResultController.Artifact artifact) {
        try (InputStream in = store.get(artifact.storageKey())) {
            MessageDigest digest = MessageDigest.getInstance("SHA-256");
            byte[] buffer = new byte[64 * 1024]; long count = 0; int read;
            while ((read = in.read(buffer)) != -1) { digest.update(buffer, 0, read); count += read; }
            if (count != artifact.byteSize() || !HexFormat.of().formatHex(digest.digest()).equalsIgnoreCase(artifact.sha256()))
                throw new IllegalArgumentException("Artifact size or checksum mismatch");
        } catch (IllegalArgumentException ex) { throw ex; }
        catch (Exception ex) { throw new IllegalArgumentException("Artifact reference is not readable", ex); }
    }

    private void persistFindings(UUID jobId, String domain, List<ProcessorResultController.Finding> findings,
                                 Map<String, UUID> artifactIds) {
        for (var finding : findings == null ? List.<ProcessorResultController.Finding>of() : findings) {
            if (finding.findingType() == null || finding.findingType().isBlank()
                    || !List.of("exploratory", "validated", "rejected").contains(finding.status())
                    || !Double.isFinite(finding.validCoverage()) || finding.validCoverage() < 0 || finding.validCoverage() > 1
                    || finding.algorithmId() == null || finding.algorithmId().isBlank()
                    || finding.algorithmVersion() == null || finding.algorithmVersion().isBlank())
                throw new IllegalArgumentException("Invalid finding metadata");
            String properties = jsonObject(finding.properties());
            String uncertainty = jsonObject(finding.uncertainty());
            UUID findingId = UUID.randomUUID();
            if (finding.geometryGeoJson() == null || finding.geometryGeoJson().isBlank()) {
                jdbc.update("""
                        insert into core.finding(id,job_id,domain,finding_type,status,geometry,properties,valid_coverage,uncertainty,algorithm_id,algorithm_version)
                        values(?,?,?,?,?,null,?::jsonb,?,?::jsonb,?,?)
                        """, findingId, jobId, domain, finding.findingType(), finding.status(), properties,
                        finding.validCoverage(), uncertainty, finding.algorithmId(), finding.algorithmVersion());
            } else {
                String geometry = finding.geometryGeoJson();
                if (!Boolean.TRUE.equals(jdbc.queryForObject("select ST_IsValid(ST_SetSRID(ST_GeomFromGeoJSON(?),4326)) and ST_SRID(ST_SetSRID(ST_GeomFromGeoJSON(?),4326))=4326", Boolean.class, geometry, geometry)))
                    throw new IllegalArgumentException("Finding geometry is invalid");
                jdbc.update("""
                        insert into core.finding(id,job_id,domain,finding_type,status,geometry,properties,valid_coverage,uncertainty,algorithm_id,algorithm_version)
                        values(?,?,?,?,?,ST_SetSRID(ST_GeomFromGeoJSON(?),4326),?::jsonb,?,?::jsonb,?,?)
                        """, findingId, jobId, domain, finding.findingType(), finding.status(), geometry,
                        properties, finding.validCoverage(), uncertainty, finding.algorithmId(), finding.algorithmVersion());
            }
            if (finding.evidence() == null || finding.evidence().isEmpty()) throw new IllegalArgumentException("Finding must include provenance evidence");
            for (var evidence : finding.evidence())
                persistEvidence(findingId, evidence, artifactIds);
        }
    }

    private void persistEvidence(UUID findingId, ProcessorResultController.Evidence evidence, Map<String, UUID> artifactIds) {
        if (evidence.kind() == null || evidence.kind().isBlank()) throw new IllegalArgumentException("Evidence kind is required");
        UUID artifactId = evidence.artifactKey() == null ? null : artifactIds.get(evidence.artifactKey());
        if (evidence.artifactKey() != null && artifactId == null) throw new IllegalArgumentException("Evidence refers to an unknown result artifact");
        UUID sourceId = null;
        if (evidence.sourceProvider() != null && evidence.sourceId() != null) {
            if (evidence.observedAt() == null || evidence.licenseId() == null || evidence.attribution() == null)
                throw new IllegalArgumentException("Source evidence requires date, license and attribution");
            OffsetDateTime observedAt = OffsetDateTime.parse(evidence.observedAt());
            jdbc.update("""
                    insert into core.source_observation(id,provider,source_id,observed_at,license_id,attribution,metadata)
                    values(?,?,?,?,?,?,?::jsonb) on conflict(provider,source_id) do nothing
                    """, UUID.randomUUID(), evidence.sourceProvider(), evidence.sourceId(), observedAt,
                    evidence.licenseId(), evidence.attribution(), jsonObject(evidence.details()));
            sourceId = jdbc.queryForObject("select id from core.source_observation where provider=? and source_id=?", UUID.class,
                    evidence.sourceProvider(), evidence.sourceId());
        }
        if (artifactId == null && sourceId == null) throw new IllegalArgumentException("Evidence requires an artifact or source observation reference");
        if (evidence.sha256() != null && artifactId != null) {
            String artifactHash = jdbc.queryForObject("select sha256 from core.artifact where id=?", String.class, artifactId).trim();
            if (!artifactHash.equalsIgnoreCase(evidence.sha256())) throw new IllegalArgumentException("Evidence checksum does not match artifact");
        }
        jdbc.update("""
                insert into core.evidence_record(id,finding_id,artifact_id,source_observation_id,kind,sha256,details)
                values(?,?,?,?,?,?,?::jsonb)
                """, UUID.randomUUID(), findingId, artifactId, sourceId, evidence.kind(), evidence.sha256(), jsonObject(evidence.details()));
    }

    private void audit(String action, String type, String id, String actor) {
        jdbc.update("insert into core.audit_event(id,actor_id,action,resource_type,resource_id,correlation_id) values(?,?,?,?,?,?)",
                UUID.randomUUID(), actor, action, type, id, "processor-callback");
    }

    private void validateEnvelope(UUID jobId, ProcessorResultController.Result result) {
        if (jobId == null || result == null || result.executionId() == null || result.workerId() == null || result.workerId().isBlank())
            throw new IllegalArgumentException("Execution identity is required");
        if (result.resultJson() == null) throw new IllegalArgumentException("Processor result metadata is required");
        jsonObject(result.resultJson());
    }
    private void validateArtifact(ProcessorResultController.Artifact artifact) {
        if (artifact.storageKey() == null || artifact.storageKey().isBlank() || artifact.storageKey().contains("..")
                || artifact.storageKey().startsWith("/") || artifact.sha256() == null || !artifact.sha256().matches("(?i)[0-9a-f]{64}")
                || artifact.byteSize() < 0 || artifact.mediaType() == null || artifact.mediaType().isBlank())
            throw new IllegalArgumentException("Invalid artifact reference");
    }
    private String jsonObject(String value) {
        if (value == null || value.isBlank()) return "{}";
        try { JsonNode node = mapper.readTree(value); if (node == null || !node.isObject()) throw new IllegalArgumentException("Expected JSON object"); return mapper.writeValueAsString(node); }
        catch (JsonProcessingException ex) { throw new IllegalArgumentException("Invalid JSON object", ex); }
    }
    private String writeJson(Object value) { try { return mapper.writeValueAsString(value); } catch (JsonProcessingException ex) { throw new IllegalArgumentException("Result is not serializable", ex); } }
    private static String sha256(String value) { try { return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(value.getBytes(java.nio.charset.StandardCharsets.UTF_8))); } catch (Exception ex) { throw new IllegalStateException(ex); } }

    private record LockedExecution(String domain, String jobState, String leaseOwner, long leaseEpoch, UUID areaId,
                                   UUID executionId, String workerId, String executionStatus, int executionAttempt, int jobAttempt) {}
    public static class JobExecutionConflictException extends RuntimeException { public JobExecutionConflictException(String message) { super(message); } }
}
