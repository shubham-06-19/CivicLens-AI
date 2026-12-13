package ai.civiclens.processor;

import ai.civiclens.processor.ResultPersistenceService;
import ai.civiclens.jobs.JobService;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;
import java.util.UUID;

@RestController @RequestMapping("/internal/v1/executions")
public class ProcessorResultController {
 private final ResultPersistenceService results; private final JobService jobs; private final String secret;
 public ProcessorResultController(ResultPersistenceService results,JobService jobs,@Value("${civiclens.processor.shared-secret:}") String secret){this.results=results;this.jobs=jobs;this.secret=secret;}
 @PostMapping("/{jobId}/result") public void result(@PathVariable UUID jobId,@RequestHeader("X-Processor-Key") String key,@RequestBody Result body){
  authenticate(key); results.persist(jobId,body);
 }
 @PostMapping("/{jobId}/failure") public void failure(@PathVariable UUID jobId,@RequestHeader("X-Processor-Key") String key,@RequestBody Failure body){
  authenticate(key); jobs.fail(jobId,body.executionId(),body.workerId(),body.errorCode(),body.retryable());
 }
 private void authenticate(String key){if(secret.isBlank()||!java.security.MessageDigest.isEqual(secret.getBytes(java.nio.charset.StandardCharsets.UTF_8),key.getBytes(java.nio.charset.StandardCharsets.UTF_8)))throw new ResponseStatusException(HttpStatus.UNAUTHORIZED);}
 public record Result(UUID executionId,String workerId,String resultJson,java.util.List<Artifact> artifacts,java.util.List<Finding> findings){}
 public record Artifact(String storageKey,String sha256,long byteSize,String mediaType,String name){}
 public record Finding(String findingType,String status,String geometryGeoJson,String properties,double validCoverage,String uncertainty,String algorithmId,String algorithmVersion,java.util.List<Evidence> evidence){}
 public record Evidence(String artifactKey,String sourceProvider,String sourceId,String observedAt,String licenseId,String attribution,String kind,String sha256,String details){}
 public record Failure(UUID executionId,String workerId,String errorCode,boolean retryable){}
}
