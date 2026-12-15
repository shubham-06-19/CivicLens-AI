package ai.civiclens.domains.nutrition;

import ai.civiclens.processor.*;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.stereotype.Component;
import java.util.*;

@Component
public class NutritionProcessorResultMapper implements DomainResultMapper {
    public boolean supports(String domain) { return "nutrition".equals(domain); }
    @SuppressWarnings("unchecked")
    public ProcessorResultController.Result map(UUID executionId,String workerId,Map<String,Object> payload,
            List<ProcessorResultController.Artifact> artifacts,ObjectMapper mapper) {
        if (!(payload.get("summary") instanceof Map<?,?> raw) || !"EXPLORATORY_ONLY".equals(raw.get("status")) || artifacts.size()<2)
            throw new IllegalArgumentException("Nutrition result is incomplete");
        Map<String,Object> summary=new LinkedHashMap<>((Map<String,Object>)raw);
        summary.remove("embedding");
        var finding=new ProcessorResultController.Finding("meal_observation_review","exploratory",null,
                ResultMappingSupport.json(mapper,summary),0.0,
                "{\"status\":\"human_review_required\",\"geospatialCoverage\":null}",
                "civiclens.meal-assisted-review","1.0.0",
                ResultMappingSupport.artifactEvidence(artifacts,"nutrition-evidence:",mapper));
        return new ProcessorResultController.Result(executionId,workerId,ResultMappingSupport.json(mapper,raw),artifacts,List.of(finding));
    }
}
