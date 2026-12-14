package ai.civiclens.domains.heat;

import ai.civiclens.processor.ProcessorResultController;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.time.OffsetDateTime;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/** Adapts a Heat processor summary into the frozen generic findings/evidence callback contract. */
public final class HeatResultMapper {
    private HeatResultMapper() {}

    public static ProcessorResultController.Result callbackResult(UUID executionId, String workerId,
            Map<String, Object> summary, List<ProcessorResultController.Artifact> artifacts, ObjectMapper mapper) {
        try {
            return new ProcessorResultController.Result(executionId, workerId, mapper.writeValueAsString(summary),
                    artifacts, List.of(finding(summary, artifacts, mapper)));
        } catch (Exception error) {
            throw new IllegalArgumentException("Unable to map Heat result to the frozen callback contract", error);
        }
    }

    @SuppressWarnings("unchecked")
    public static ProcessorResultController.Finding finding(Map<String, Object> summary,
            List<ProcessorResultController.Artifact> artifacts, ObjectMapper mapper) {
        try {
            if (!"EXPLORATORY_ONLY".equals(summary.get("status")))
                throw new IllegalArgumentException("Heat findings must retain EXPLORATORY_ONLY status");
            Map<String, Object> landsat = (Map<String, Object>) summary.get("landsat");
            Map<String, Object> sentinel = (Map<String, Object>) summary.get("sentinel2");
            Map<String, Object> quality = (Map<String, Object>) landsat.get("quality");
            double coverage = ((Number) quality.get("coverage_percent")).doubleValue() / 100.0;
            if (!Double.isFinite(coverage) || coverage < 0 || coverage > 1)
                throw new IllegalArgumentException("Heat coverage must be finite and in [0,1]");
            var evidence = new java.util.ArrayList<ProcessorResultController.Evidence>();
            evidence.add(new ProcessorResultController.Evidence(null, "USGS Landsat Collection 2",
                    (String) landsat.get("scene_id"), (String) landsat.get("observation_datetime"),
                    "USGS Landsat Collection 2 public domain", "USGS Landsat Collection 2 Level-2",
                    "thermal_observation", null,
                    mapper.writeValueAsString(Map.of("temperatureUnits", "Celsius", "scaleAppliedOnce", true))));
            evidence.add(new ProcessorResultController.Evidence(null, "Element 84 Earth Search",
                    (String) sentinel.get("scene_id"), (String) sentinel.get("observation_datetime"),
                    "Copernicus Sentinel-2 terms; collection license must be reviewed for redistribution",
                    "Copernicus Sentinel-2 L2A", "vegetation_observation", null,
                    mapper.writeValueAsString(Map.of("dateDifferenceDays", sentinel.get("date_difference_days")))));
            for (var artifact : artifacts) {
                evidence.add(new ProcessorResultController.Evidence(artifact.storageKey(), null, null, null,
                        null, null, "heat_analysis_artifact:" + artifact.name(), artifact.sha256(), "{}"));
            }
            return new ProcessorResultController.Finding("relative_heat_and_vegetation", "exploratory", null,
                    mapper.writeValueAsString(summary), coverage,
                    mapper.writeValueAsString(Map.of("thermal", landsat.get("uncertainty_statistics_k"),
                            "temporalCompatible", sentinel.get("temporally_compatible"))),
                    (String) summary.get("algorithm_id"), (String) summary.get("algorithm_version"), evidence);
        } catch (Exception error) {
            throw new IllegalArgumentException("Heat result does not match the generic finding contract", error);
        }
    }

    public static void validateObservationDates(Map<String, Object> summary) {
        try {
            var landsat = (Map<?, ?>) summary.get("landsat");
            var sentinel = (Map<?, ?>) summary.get("sentinel2");
            OffsetDateTime.parse((String) landsat.get("observation_datetime"));
            OffsetDateTime.parse((String) sentinel.get("observation_datetime"));
        } catch (RuntimeException error) {
            throw new IllegalArgumentException("Heat source observation timestamps must be ISO-8601", error);
        }
    }
}
