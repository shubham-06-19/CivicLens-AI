package ai.civiclens.processor;

import ai.civiclens.jobs.JobService;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;
import java.util.UUID;

@RestController @RequestMapping("/internal/v1/executions")
public class ProcessorResultController {
 private final JobService jobs; private final String secret;
 public ProcessorResultController(JobService jobs,@Value("${civiclens.processor.shared-secret:}") String secret){this.jobs=jobs;this.secret=secret;}
 @PostMapping("/{jobId}/result") public void result(@PathVariable UUID jobId,@RequestHeader("X-Processor-Key") String key,@RequestBody Result body){
  authenticate(key); jobs.complete(jobId,body.executionId(),body.workerId(),body.resultJson());
 }
 @PostMapping("/{jobId}/failure") public void failure(@PathVariable UUID jobId,@RequestHeader("X-Processor-Key") String key,@RequestBody Failure body){
  authenticate(key); jobs.fail(jobId,body.workerId(),body.errorCode(),body.retryable());
 }
 private void authenticate(String key){if(secret.isBlank()||!java.security.MessageDigest.isEqual(secret.getBytes(java.nio.charset.StandardCharsets.UTF_8),key.getBytes(java.nio.charset.StandardCharsets.UTF_8)))throw new ResponseStatusException(HttpStatus.UNAUTHORIZED);}
 public record Result(UUID executionId,String workerId,String resultJson){}
 public record Failure(String workerId,String errorCode,boolean retryable){}
}
