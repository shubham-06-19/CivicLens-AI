package ai.civiclens.jobs;

import jakarta.validation.Valid;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.Authentication;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.*;
import java.net.URI;
import java.util.Map;
import java.util.UUID;

@RestController @RequestMapping("/api/v1")
public class JobController {
 private final JobService jobs;
 public JobController(JobService jobs){this.jobs=jobs;}
 @PreAuthorize("hasAnyRole(\'ANALYST\',\'ADMIN\')")
 @PostMapping("/{domain}/analyses") public ResponseEntity<?> submit(@PathVariable String domain,@RequestHeader("Idempotency-Key") String key,@RequestHeader(value="X-Correlation-ID",required=false) String correlation,@Valid @RequestBody Request body,Authentication auth){
  if(!domain.matches("water|flood|heat|nutrition|roads|intelligence|sanitation|education|development")) throw new IllegalArgumentException("Unsupported domain");
  var receipt=jobs.submit(domain,body.areaId(),key,body.parameterVersion(),body.parameters()==null?Map.of():body.parameters(),correlation==null?UUID.randomUUID().toString():correlation);
  return ResponseEntity.accepted().location(URI.create("/api/v1/jobs/"+receipt.id())).body(Map.of("jobId",receipt.id(),"state",receipt.state(),"statusUrl","/api/v1/jobs/"+receipt.id(),"correlationId",correlation==null?"generated":correlation));
 }
 @PreAuthorize("hasAnyRole(\'VIEWER\',\'ANALYST\',\'REVIEWER\',\'ADMIN\')")
 @GetMapping("/jobs/{id}") public JobService.JobView get(@PathVariable UUID id){return jobs.get(id);}
 @PreAuthorize("hasAnyRole(\'ANALYST\',\'ADMIN\')")
 @PostMapping("/jobs/{id}/cancellation") public ResponseEntity<Void> cancel(@PathVariable UUID id){jobs.cancel(id);return ResponseEntity.accepted().build();}
 public record Request(@NotNull UUID areaId,@Size(max=100) java.util.List<UUID> sourceObservationIds,@Size(max=64) String parameterVersion,Map<String,Object> parameters){}
}
