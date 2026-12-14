package ai.civiclens.flood;

import ai.civiclens.jobs.JobService;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.http.ResponseEntity;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.Authentication;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;

import java.net.URI;
import java.time.OffsetDateTime;
import java.util.*;

/** Flood-owned API for submitting and reading exploratory SAR comparisons. */
@RestController
@RequestMapping("/api/v1/flood/runs")
public class FloodController {
    static final String BASELINE = "E04_SAR_MRS_22MAY2024_143233755667_12533_STUC00ZTD_16054_6_DH_D_R_N27672_E095662";
    static final String EVENT = "E04_SAR_MRS_25JUN2024_177233750989_13047_STUC00ZTD_16870_6_DH_D_R_N27672_E095655";
    private static final String ATTRIBUTION = "Source: ISRO/NRSC Bhoonidhi, EOS-04 MRS Level-2B; redistribution rights require provider review.";
    private final JobService jobs;
    private final JdbcTemplate jdbc;
    private final ObjectMapper mapper;

    public FloodController(JobService jobs, JdbcTemplate jdbc, ObjectMapper mapper) {
        this.jobs = jobs; this.jdbc = jdbc; this.mapper = mapper;
    }

    @PostMapping
    @Transactional
    @PreAuthorize("hasAnyRole('ANALYST','ADMIN')")
    public ResponseEntity<Map<String,Object>> submit(@RequestHeader("Idempotency-Key") String key,
            @RequestHeader(value="X-Correlation-ID", required=false) String correlation,
            @RequestBody Request request, Authentication auth) {
        validate(request);
        requireArea(request.areaId(), auth);
        UUID baselineId = upsertObservation(BASELINE, OffsetDateTime.parse("2024-05-22T23:42:33Z"));
        UUID eventId = upsertObservation(EVENT, OffsetDateTime.parse("2024-06-25T23:37:50Z"));
        Map<String,Object> parameters = new LinkedHashMap<>();
        parameters.put("baselineSceneId", BASELINE); parameters.put("eventSceneId", EVENT);
        parameters.put("baselineObservationId", baselineId.toString()); parameters.put("eventObservationId", eventId.toString());
        parameters.put("acquireBaseline", request.acquireBaseline());
        parameters.put("incidenceToleranceDeg", request.incidenceToleranceDeg());
        parameters.put("speckleFilter", request.speckleFilter()); parameters.put("waterThresholdOffsetDb", request.waterThresholdOffsetDb());
        parameters.put("changePercentile", request.changePercentile()); parameters.put("status", "EXPLORATORY_ONLY");
        String corr = correlation == null || correlation.isBlank() ? UUID.randomUUID().toString() : correlation;
        JobService.JobReceipt receipt = jobs.submit("flood", request.areaId(), key, "eos04-flood-v1", parameters, corr);
        jdbc.update("""
            insert into flood.analysis_selection(job_id,area_id,baseline_observation_id,event_observation_id,
                incidence_tolerance_deg,speckle_filter,water_threshold_offset_db,change_percentile)
            values(?,?,?,?,?,?,?,?) on conflict(job_id) do nothing
            """, receipt.id(), request.areaId(), baselineId, eventId, request.incidenceToleranceDeg(),
                request.speckleFilter(), request.waterThresholdOffsetDb(), request.changePercentile());
        jdbc.update("insert into core.audit_event(id,actor_id,action,resource_type,resource_id,correlation_id,safe_metadata) values(?,?,?,?,?,?,?::jsonb)",
                UUID.randomUUID(), auth.getName(), "flood.analysis.submitted", "analysis_job", receipt.id().toString(), corr,
                "{\"status\":\"EXPLORATORY_ONLY\"}");
        return ResponseEntity.accepted().location(URI.create("/api/v1/flood/runs/" + receipt.id()))
                .body(Map.of("jobId", receipt.id(), "state", receipt.state(), "statusUrl", "/api/v1/flood/runs/" + receipt.id(), "correlationId", corr));
    }

    @GetMapping("/{jobId}")
    @PreAuthorize("hasAnyRole('VIEWER','ANALYST','REVIEWER','ADMIN')")
    public Map<String,Object> get(@PathVariable UUID jobId, Authentication auth,
            @RequestHeader(value="X-Correlation-ID", required=false) String correlation) {
        requireJob(jobId, auth);
        jdbc.update("insert into core.audit_event(id,actor_id,action,resource_type,resource_id,correlation_id) values(?,?,?,?,?,?)",
                UUID.randomUUID(), auth.getName(), "flood.analysis.read", "analysis_job", jobId.toString(),
                correlation == null || correlation.isBlank() ? UUID.randomUUID().toString() : correlation);
        JobService.JobView job = jobs.get(jobId);
        Map<String,Object> selection = jdbc.queryForMap("""
            select s.job_id "jobId",s.baseline_observation_id "baselineObservationId",b.source_id "baselineSceneId",b.observed_at "baselineObservedAt",
                   s.event_observation_id "eventObservationId",e.source_id "eventSceneId",e.observed_at "eventObservedAt",
                   s.incidence_tolerance_deg "incidenceToleranceDeg",s.speckle_filter "speckleFilter",s.water_threshold_offset_db "waterThresholdOffsetDb",s.change_percentile "changePercentile"
            from flood.analysis_selection s join core.source_observation b on b.id=s.baseline_observation_id
            join core.source_observation e on e.id=s.event_observation_id where s.job_id=?
            """, jobId);
        List<Map<String,Object>> findings = jdbc.queryForList("select id, finding_type \"findingType\",status,properties::text properties,valid_coverage \"validCoverage\",uncertainty::text uncertainty from core.finding where job_id=? and domain='flood' order by created_at desc", jobId);
        for (Map<String,Object> finding : findings) {
            var raw = parseJson((String) finding.get("properties"));
            if (raw instanceof com.fasterxml.jackson.databind.JsonNode node && node.has("result")) {
                finding.put("findingType", "flood_exploratory_analysis");
                finding.put("properties", node.get("result"));
                finding.put("status", "exploratory");
            } else finding.put("properties", raw);
            finding.put("uncertainty", parseJson((String) finding.get("uncertainty")));
        }
        List<Map<String,Object>> artifacts = jdbc.queryForList("""
            select a.id,a.storage_key "storageKey",a.sha256,a.byte_size "byteSize",a.media_type "mediaType",
                   e.id "evidenceId",e.kind "evidenceKind"
            from core.artifact a join core.analysis_job_artifact ja on ja.artifact_id=a.id
            left join core.evidence_record e on e.artifact_id=a.id
            where ja.job_id=? order by a.storage_key
            """, jobId);
        return Map.of("job", job, "selection", selection, "findings", findings, "artifacts", artifacts, "status", "EXPLORATORY_ONLY",
                "limitations", List.of("Candidate classes are not confirmed flood extent.", "No independent accuracy validation was executed.", "No population exposure or forecast is provided."));
    }

    private UUID upsertObservation(String scene, OffsetDateTime date) {
        jdbc.update("""
            insert into core.source_observation(id,provider,source_id,observed_at,license_id,attribution,metadata)
            values(?,?,?,?,?,?,?::jsonb) on conflict(provider,source_id) do update set observed_at=excluded.observed_at
            """, UUID.randomUUID(), "ISRO/NRSC Bhoonidhi", scene, date, "Bhoonidhi-terms-review-required", ATTRIBUTION,
                "{\"collection\":\"EOS-04_SAR-MRS_L2B\",\"processingLevel\":\"Level-2B\",\"analysisStatus\":\"EXPLORATORY_ONLY\"}");
        return jdbc.queryForObject("select id from core.source_observation where provider=? and source_id=?", UUID.class, "ISRO/NRSC Bhoonidhi", scene);
    }

    void validate(Request r) {
        if (r == null || r.areaId() == null) throw new IllegalArgumentException("areaId is required");
        if (!BASELINE.equals(r.baselineSceneId()) || !EVENT.equals(r.eventSceneId())) throw new IllegalArgumentException("only the geometry-assessed May 22 and June 25 scenes are currently supported");
        if (!Double.isFinite(r.incidenceToleranceDeg()) || (r.incidenceToleranceDeg() != 1.0 && r.incidenceToleranceDeg() != 2.0 && r.incidenceToleranceDeg() != 3.0)) throw new IllegalArgumentException("incidenceToleranceDeg must be 1, 2, or 3");
        if (!Set.of("none", "median3-db").contains(r.speckleFilter())) throw new IllegalArgumentException("unsupported speckle filter");
        if (!Double.isFinite(r.waterThresholdOffsetDb()) || r.waterThresholdOffsetDb() < -1 || r.waterThresholdOffsetDb() > 1) throw new IllegalArgumentException("waterThresholdOffsetDb is outside the validated exploratory range");
        if (!Set.of(90.0,95.0,99.0).contains(r.changePercentile())) throw new IllegalArgumentException("changePercentile must be 90, 95, or 99");
    }
    private void requireArea(UUID id, Authentication auth) {
        if (!Boolean.TRUE.equals(jdbc.queryForObject("select exists(select 1 from core.area_of_interest where id=? and (created_by=? or ?) and ST_Equals(boundary,ST_Multi(ST_MakeEnvelope(94.85,27.35,94.98,27.50,4326))))", Boolean.class, id, auth.getName(), isAdmin(auth)))) throw new org.springframework.web.server.ResponseStatusException(org.springframework.http.HttpStatus.NOT_FOUND);
    }
    private void requireJob(UUID id, Authentication auth) {
        if (!Boolean.TRUE.equals(jdbc.queryForObject("select exists(select 1 from flood.analysis_selection s join core.area_of_interest a on a.id=s.area_id where s.job_id=? and (a.created_by=? or ?))", Boolean.class, id, auth.getName(), isAdmin(auth)))) throw new org.springframework.web.server.ResponseStatusException(org.springframework.http.HttpStatus.NOT_FOUND);
    }
    private boolean isAdmin(Authentication auth) { return auth.getAuthorities().stream().anyMatch(a -> a.getAuthority().equals("ROLE_ADMIN")); }
    private Object parseJson(String raw) { try { return mapper.readTree(raw); } catch (Exception ex) { return Map.of(); } }
    public record Request(UUID areaId, String baselineSceneId, String eventSceneId, double incidenceToleranceDeg,
                          String speckleFilter, double waterThresholdOffsetDb, double changePercentile, boolean acquireBaseline) {}
}
