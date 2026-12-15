package ai.civiclens.processor;

import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/** Domain-owned adapter from processor output into the frozen core result contract. */
public interface DomainResultMapper {
    boolean supports(String domain);
    ProcessorResultController.Result map(UUID executionId, String workerId, Map<String,Object> payload,
            List<ProcessorResultController.Artifact> artifacts, ObjectMapper mapper);
}
