package ai.civiclens.domains.education;

import ai.civiclens.processor.*;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.stereotype.Component;
import java.util.*;

@Component
public class EducationProcessorResultMapper implements DomainResultMapper {
    public boolean supports(String domain) { return "education".equals(domain); }

    @SuppressWarnings("unchecked")
    public ProcessorResultController.Result map(UUID executionId, String workerId, Map<String,Object> payload,
            List<ProcessorResultController.Artifact> artifacts, ObjectMapper json) {
        if (!(payload.get("summary") instanceof Map<?,?> raw) || !"education".equals(raw.get("domain"))
                || !"EXPLORATORY_ONLY".equals(raw.get("status")) || artifacts.size()!=2)
            throw new IllegalArgumentException("Incomplete Education result");
        Map<String,Object> result=(Map<String,Object>)raw;
        var image=artifacts.stream().filter(a->a.storageKey().startsWith("education-input/education/")
                && a.sha256().equals(result.get("image_sha256"))).findFirst()
                .orElseThrow(()->new IllegalArgumentException("Education image evidence missing"));
        var source=new ProcessorResultController.Evidence(null,"Authorized facility photograph",
                Objects.toString(result.get("photoId")),Objects.toString(result.get("capturedAt")),
                Objects.toString(result.get("license")),Objects.toString(result.get("attribution")),
                "education-facility-source",image.sha256(),ResultMappingSupport.json(json,
                Map.of("facilityId",result.get("facilityId"),"category",result.get("category"))));
        var finding=new ProcessorResultController.Finding("education_facility_observation","exploratory",null,
                ResultMappingSupport.json(json,result),0,
                "{\"status\":\"human_review_required\",\"automatedDetection\":\"unavailable\"}",
                "civiclens.education-assisted-review","1.0.0",
                List.of(source, new ProcessorResultController.Evidence(image.storageKey(),null,null,null,null,null,
                        "education-facility-image",image.sha256(),"{}")));
        return new ProcessorResultController.Result(executionId,workerId,ResultMappingSupport.json(json,result),
                artifacts,List.of(finding));
    }
}
