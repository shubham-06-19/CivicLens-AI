package ai.civiclens.domains.heat;

import ai.civiclens.processor.*;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.stereotype.Component;
import java.util.*;

@Component
public class HeatProcessorResultMapper implements DomainResultMapper {
    public boolean supports(String domain) { return "heat".equals(domain); }
    @SuppressWarnings("unchecked")
    public ProcessorResultController.Result map(UUID executionId,String workerId,Map<String,Object> payload,
            List<ProcessorResultController.Artifact> artifacts,ObjectMapper mapper) {
        Map<String,Object> summary=(Map<String,Object>)payload.get("summary");
        if(summary==null) throw new IllegalArgumentException("Heat result lacks summary");
        return new ProcessorResultController.Result(executionId,workerId,ResultMappingSupport.json(mapper,summary),
                artifacts,List.of(HeatResultMapper.finding(summary,artifacts,mapper)));
    }
}
