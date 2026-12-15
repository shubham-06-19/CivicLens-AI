package ai.civiclens.jobs;

import jakarta.validation.Valid;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.Authentication;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.web.bind.annotation.*;
import java.net.URI;
import java.util.Map;
import java.util.UUID;

@RestController @RequestMapping("/api/v1")
public class JobController {
 private final JobService jobs;
 private final JdbcTemplate jdbc;
 public JobController(JobService jobs,JdbcTemplate jdbc){this.jobs=jobs;this.jdbc=jdbc;}
 @PreAuthorize("hasAnyRole(\'ANALYST\',\'ADMIN\')")
 @PostMapping("/{domain}/analyses") public ResponseEntity<?> submit(@PathVariable String domain,@RequestHeader("Idempotency-Key") String key,@RequestHeader(value="X-Correlation-ID",required=false) String correlation,@Valid @RequestBody Request body,Authentication auth){
  if (java.util.Set.of("sanitation","education","development").contains(domain))
   throw new IllegalArgumentException("Use the domain submission endpoint");
  if(!domain.matches("water|flood|heat|atmosphere|nutrition|roads|intelligence|sanitation|education|development")) throw new IllegalArgumentException("Unsupported domain");
  requireAreaAccess(body.areaId(),auth);
  var receipt=jobs.submit(domain,body.areaId(),key,body.parameterVersion(),body.parameters()==null?Map.of():body.parameters(),correlation==null?UUID.randomUUID().toString():correlation);
  audit(auth,"analysis.submitted","analysis_job",receipt.id().toString(),correlation);
  return ResponseEntity.accepted().location(URI.create("/api/v1/jobs/"+receipt.id())).body(Map.of("jobId",receipt.id(),"state",receipt.state(),"statusUrl","/api/v1/jobs/"+receipt.id(),"correlationId",correlation==null?"generated":correlation));
 }
 @PreAuthorize("hasAnyRole('ANALYST','ADMIN')")
 @PostMapping("/diagnostics/analyses") public ResponseEntity<?> submitDiagnostic(@RequestHeader("Idempotency-Key") String key,@RequestHeader(value="X-Correlation-ID",required=false) String correlation,@Valid @RequestBody Request body,Authentication auth){
  requireAreaAccess(body.areaId(),auth);
  String requestCorrelation=correlation==null?UUID.randomUUID().toString():correlation;
  var receipt=jobs.submit("smoke",body.areaId(),key,body.parameterVersion()==null?"diagnostic-v1":body.parameterVersion(),body.parameters()==null?Map.of():body.parameters(),requestCorrelation);
  audit(auth,"diagnostic.submitted","analysis_job",receipt.id().toString(),requestCorrelation);
  return ResponseEntity.accepted().location(URI.create("/api/v1/jobs/"+receipt.id())).body(Map.of("jobId",receipt.id(),"state",receipt.state(),"statusUrl","/api/v1/jobs/"+receipt.id(),"correlationId",requestCorrelation));
 }
 @PreAuthorize("hasAnyRole(\'VIEWER\',\'ANALYST\',\'REVIEWER\',\'ADMIN\')")
 @GetMapping("/jobs/{id}") public JobService.JobView get(@PathVariable UUID id,Authentication auth,@RequestHeader(value="X-Correlation-ID",required=false) String correlation){requireJobAccess(id,auth);audit(auth,"analysis.read","analysis_job",id.toString(),correlation);return jobs.get(id);}
 @PreAuthorize("hasAnyRole(\'ANALYST\',\'ADMIN\')")
 @PostMapping("/jobs/{id}/cancellation") public ResponseEntity<Void> cancel(@PathVariable UUID id,Authentication auth,@RequestHeader(value="X-Correlation-ID",required=false) String correlation){requireJobAccess(id,auth);jobs.cancel(id);audit(auth,"analysis.cancel_requested","analysis_job",id.toString(),correlation);return ResponseEntity.accepted().build();}
 private void requireAreaAccess(UUID id,Authentication auth){if(!Boolean.TRUE.equals(jdbc.queryForObject("select exists(select 1 from core.area_of_interest where id=? and (created_by=? or ?))",Boolean.class,id,auth.getName(),isAdmin(auth))))throw new org.springframework.web.server.ResponseStatusException(org.springframework.http.HttpStatus.NOT_FOUND);}
 private void requireJobAccess(UUID id,Authentication auth){if(!Boolean.TRUE.equals(jdbc.queryForObject("select exists(select 1 from core.analysis_job j join core.area_of_interest a on a.id=j.area_id where j.id=? and (a.created_by=? or ?))",Boolean.class,id,auth.getName(),isAdmin(auth))))throw new org.springframework.web.server.ResponseStatusException(org.springframework.http.HttpStatus.NOT_FOUND);}
 private boolean isAdmin(Authentication auth){return auth.getAuthorities().stream().anyMatch(a->a.getAuthority().equals("ROLE_ADMIN"));}
 private void audit(Authentication auth,String action,String type,String id,String correlation){jdbc.update("insert into core.audit_event(id,actor_id,action,resource_type,resource_id,correlation_id) values(?,?,?,?,?,?)",UUID.randomUUID(),auth.getName(),action,type,id,correlation==null?UUID.randomUUID().toString():correlation);}
 public record Request(@NotNull UUID areaId,@Size(max=100) java.util.List<UUID> sourceObservationIds,@Size(max=64) String parameterVersion,Map<String,Object> parameters){}
}
