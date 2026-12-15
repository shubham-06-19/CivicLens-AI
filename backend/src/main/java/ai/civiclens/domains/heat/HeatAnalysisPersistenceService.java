package ai.civiclens.domains.heat;

import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import ai.civiclens.processor.DomainResultPersistenceHook;
import org.springframework.transaction.annotation.Transactional;
import java.util.Map;
import java.util.UUID;
import java.time.OffsetDateTime;

/** Heat-specific durable summary index; the core callback owns generic findings and artifacts. */
@Service
public class HeatAnalysisPersistenceService implements DomainResultPersistenceHook {
    private final JdbcTemplate jdbc;
    private final ObjectMapper mapper;
    public HeatAnalysisPersistenceService(JdbcTemplate jdbc, ObjectMapper mapper) { this.jdbc = jdbc; this.mapper = mapper; }

    @Override public boolean supports(String domain) { return "heat".equals(domain); }
    @Override public void persist(UUID jobId, String summaryJson) { persistSummary(jobId, summaryJson); }

    @Transactional
    public void persistSummary(UUID jobId, String summaryJson) {
        try {
            Map<String, Object> summary = mapper.readValue(summaryJson, new TypeReference<>() {});
            HeatResultMapper.validateObservationDates(summary);
            if (!"EXPLORATORY_ONLY".equals(summary.get("status")))
                throw new IllegalArgumentException("Heat results must retain EXPLORATORY_ONLY status");
            Map<?, ?> landsat = (Map<?, ?>) summary.get("landsat");
            Map<?, ?> sentinel = (Map<?, ?>) summary.get("sentinel2");
            Map<?, ?> quality = (Map<?, ?>) landsat.get("quality");
            double coverage = ((Number) quality.get("coverage_percent")).doubleValue() / 100.0;
            if (!Double.isFinite(coverage) || coverage < 0 || coverage > 1)
                throw new IllegalArgumentException("Heat coverage must be finite and in [0,1]");
            var incomingTree = mapper.valueToTree(summary);
            var existing = jdbc.query("select summary::text from heat.analysis_record where job_id=?",
                    (rs, rowNum) -> rs.getString(1), jobId);
            if (!existing.isEmpty()) {
                if (!mapper.readTree(existing.get(0)).equals(incomingTree))
                    throw new IllegalStateException("A different Heat result is already persisted for this job");
                return;
            }
            jdbc.update("""
                    insert into heat.analysis_record(job_id,landsat_scene_id,landsat_observed_at,
                      sentinel_scene_id,sentinel_observed_at,algorithm_id,algorithm_version,
                      analysis_status,valid_coverage,summary)
                    values(?,?,?,?,?,?,?,'EXPLORATORY_ONLY',?,?::jsonb)
                    """, jobId, landsat.get("scene_id"), OffsetDateTime.parse((String) landsat.get("observation_datetime")),
                    sentinel.get("scene_id"), OffsetDateTime.parse((String) sentinel.get("observation_datetime")), summary.get("algorithm_id"),
                    summary.get("algorithm_version"), coverage, summaryJson);
        } catch (Exception error) {
            throw new IllegalArgumentException("Unable to persist Heat analysis summary", error);
        }
    }
}
