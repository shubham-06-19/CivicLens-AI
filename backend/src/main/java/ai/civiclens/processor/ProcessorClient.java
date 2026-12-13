package ai.civiclens.processor;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;
import java.time.Instant;
import java.util.List;import java.util.Map;import java.util.UUID;

@Component public class ProcessorClient {
 private final RestClient client;
 public ProcessorClient(RestClient.Builder builder,@Value("${civiclens.processor.base-url:http://localhost:8000}") String base){this.client=builder.baseUrl(base).build();}
 public Accepted submit(ExecutionRequest request,String serviceToken){return client.post().uri("/internal/v1/executions").header("Authorization","Bearer "+serviceToken).body(request).retrieve().body(Accepted.class);}
 public record ExecutionRequest(UUID executionId,UUID jobId,String domain,String operation,String contractVersion,List<ArtifactRef> inputs,Map<String,Object> parameters,Instant deadline){}
 public record ArtifactRef(String id,String sha256,String mediaType,long byteSize){}
 public record Accepted(UUID executionId,String state){}
}
