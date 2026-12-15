package ai.civiclens.domains.roads;

import ai.civiclens.processor.*;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.stereotype.Component;
import java.util.*;

/** Maps camera observations to generic findings. A point is a camera position, not a defect location. */
@Component
public class RoadsProcessorResultMapper implements DomainResultMapper {
    public boolean supports(String domain) { return "roads".equals(domain); }

    @SuppressWarnings("unchecked")
    public ProcessorResultController.Result map(UUID executionId, String workerId, Map<String,Object> payload,
            List<ProcessorResultController.Artifact> artifacts, ObjectMapper mapper) {
        Map<String,Object> summary = (Map<String,Object>) payload.get("summary");
        if (summary == null || !"roads".equals(summary.get("domain")))
            throw new IllegalArgumentException("Roads result lacks its summary");
        List<ProcessorResultController.Finding> findings = new ArrayList<>();
        for (Map<String,Object> observation : ResultMappingSupport.maps(summary.get("observations"))) {
            Object id = observation.get("image_id"), captured = observation.get("captured_at");
            Object key = observation.get("image_artifact_key");
            if (id == null || captured == null || key == null) throw new IllegalArgumentException("Roads observation lacks provenance");
            double lon = ((Number) observation.get("longitude")).doubleValue();
            double lat = ((Number) observation.get("latitude")).doubleValue();
            if (!Double.isFinite(lon) || !Double.isFinite(lat) || Math.abs(lon)>180 || Math.abs(lat)>90)
                throw new IllegalArgumentException("Invalid Roads camera position");
            var image = artifacts.stream().filter(a -> a.storageKey().equals(key)).findFirst()
                    .orElseThrow(() -> new IllegalArgumentException("Roads image artifact is missing"));
            var source = new ProcessorResultController.Evidence(null, "Mapillary", id.toString(), captured.toString(),
                    "CC BY-SA 4.0", Objects.toString(observation.get("attribution")), "road-street-image",
                    Objects.toString(observation.get("sha256")), ResultMappingSupport.json(mapper, observation));
            var imageEvidence = new ProcessorResultController.Evidence(image.storageKey(), null, null, null, null,
                    null, "roads_analysis_artifact:" + image.name(), image.sha256(), "{}");
            String point = ResultMappingSupport.json(mapper, Map.of("type", "Point", "coordinates", List.of(lon,lat)));
            findings.add(new ProcessorResultController.Finding("road_camera_observation", "exploratory", point,
                    ResultMappingSupport.json(mapper, observation), 0, ResultMappingSupport.json(mapper,
                    Map.of("automatedDetection", "UNAVAILABLE", "locationMeaning", "camera position")),
                    "road-image-review", "1.0.0", List.of(source, imageEvidence)));
        }
        return new ProcessorResultController.Result(executionId, workerId, ResultMappingSupport.json(mapper, summary), artifacts, findings);
    }
}
