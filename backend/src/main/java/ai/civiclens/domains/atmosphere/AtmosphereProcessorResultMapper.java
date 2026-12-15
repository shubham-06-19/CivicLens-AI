package ai.civiclens.domains.atmosphere;

import ai.civiclens.processor.*;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.stereotype.Component;
import java.util.*;

@Component
public class AtmosphereProcessorResultMapper implements DomainResultMapper {
    public boolean supports(String domain) { return "atmosphere".equals(domain); }
    @SuppressWarnings("unchecked")
    public ProcessorResultController.Result map(UUID executionId,String workerId,Map<String,Object> payload,
            List<ProcessorResultController.Artifact> artifacts,ObjectMapper mapper) {
        Map<String,Object> raw=(Map<String,Object>)payload.get("finding");
        if(raw==null) throw new IllegalArgumentException("Atmosphere result lacks finding metadata");
        List<ProcessorResultController.Evidence> evidence=new ArrayList<>();
        for(Map<String,Object> item:ResultMappingSupport.maps(raw.get("evidence"))) {
            if(item.get("sourceId")!=null) evidence.add(new ProcessorResultController.Evidence(null,
                    Objects.toString(item.get("sourceProvider")),Objects.toString(item.get("sourceId")),
                    Objects.toString(item.get("observedAt")),Objects.toString(item.get("licenseId")),
                    Objects.toString(item.get("attribution")),Objects.toString(item.get("kind")),
                    (String)item.get("sha256"),ResultMappingSupport.json(mapper,item.get("details"))));
        }
        evidence.addAll(ResultMappingSupport.artifactEvidence(artifacts,"atmosphere-analysis-artifact:",mapper));
        double coverage=((Number)raw.getOrDefault("validCoverage",0)).doubleValue();
        var finding=new ProcessorResultController.Finding(Objects.toString(raw.get("findingType"),"regional_aerosol_optical_thickness"),
                "exploratory",(String)raw.get("geometryGeoJson"),ResultMappingSupport.json(mapper,raw.get("properties")),
                coverage,ResultMappingSupport.json(mapper,raw.get("uncertainty")),Objects.toString(raw.get("algorithmId")),
                Objects.toString(raw.get("algorithmVersion")),evidence);
        return new ProcessorResultController.Result(executionId,workerId,ResultMappingSupport.json(mapper,payload),artifacts,List.of(finding));
    }
}
