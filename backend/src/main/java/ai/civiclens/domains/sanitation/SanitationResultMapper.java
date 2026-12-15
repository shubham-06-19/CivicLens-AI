package ai.civiclens.domains.sanitation;

import ai.civiclens.processor.*;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.stereotype.Component;
import java.util.*;

@Component
public class SanitationResultMapper implements DomainResultMapper {
    public boolean supports(String domain){return "sanitation".equals(domain);}
    @SuppressWarnings("unchecked")
    public ProcessorResultController.Result map(UUID execution,String worker,Map<String,Object> payload,
            List<ProcessorResultController.Artifact> artifacts,ObjectMapper json) {
        if(!(payload.get("summary") instanceof Map<?,?> raw) || !"sanitation".equals(raw.get("domain"))
          || !"EXPLORATORY_ONLY".equals(raw.get("status")) || !raw.containsKey("observations"))
            throw new IllegalArgumentException("Invalid sanitation result");
        var summary=(Map<String,Object>)raw;
        List<ProcessorResultController.Finding> findings=new ArrayList<>();
        List<Map<String,Object>> safeObservations=new ArrayList<>();
        for(var o:ResultMappingSupport.maps(summary.get("observations"))) {
            var safe=new LinkedHashMap<>(o);safe.remove("embedding");safeObservations.add(safe);
            double lon=((Number)o.get("longitude")).doubleValue(),lat=((Number)o.get("latitude")).doubleValue();
            if(!Double.isFinite(lon)||!Double.isFinite(lat)||Math.abs(lon)>180||Math.abs(lat)>90)
                throw new IllegalArgumentException("Invalid observation location");
            var image=artifacts.stream().filter(a->a.storageKey().equals(o.get("image_key"))).findFirst()
                .orElseThrow(()->new IllegalArgumentException("Missing observation image"));
            if(!image.sha256().equals(o.get("sha256")))throw new IllegalArgumentException("Image checksum mismatch");
            var source=new ProcessorResultController.Evidence(null,Objects.toString(o.get("provider")),Objects.toString(o.get("source_id")),
              Objects.toString(o.get("captured_at")),Objects.toString(o.get("license")),Objects.toString(o.get("attribution")),
              "sanitation-source",image.sha256(),ResultMappingSupport.json(json,safe));
            var artifact=new ProcessorResultController.Evidence(image.storageKey(),null,null,null,null,null,"sanitation-image",image.sha256(),"{}");
            String point=ResultMappingSupport.json(json,Map.of("type","Point","coordinates",List.of(lon,lat)));
            findings.add(new ProcessorResultController.Finding("sanitation_observation","exploratory",point,
              ResultMappingSupport.json(json,safe),0,"{\"status\":\"human_review_required\"}",
              "civiclens.sanitation-assisted-review","1.0.0",List.of(source,artifact)));
        }
        var safe=new LinkedHashMap<>(summary);safe.put("observations",safeObservations);
        return new ProcessorResultController.Result(execution,worker,ResultMappingSupport.json(json,safe),artifacts,findings);
    }
}
