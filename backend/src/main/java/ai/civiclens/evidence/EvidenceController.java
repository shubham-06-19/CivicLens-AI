package ai.civiclens.evidence;

import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.core.Authentication;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.*;
import java.util.*;

@RestController @RequestMapping("/api/v1")
public class EvidenceController {
 private final JdbcTemplate jdbc; public EvidenceController(JdbcTemplate jdbc){this.jdbc=jdbc;}
 @PreAuthorize("hasAnyRole(\'VIEWER\',\'ANALYST\',\'REVIEWER\',\'ADMIN\')")
 @GetMapping("/evidence/{id}") public Map<String,Object> evidence(@PathVariable UUID id,Authentication auth){return jdbc.queryForMap("select e.id,e.finding_id,e.artifact_id,e.source_observation_id,e.kind,e.sha256,e.details,e.created_at from core.evidence_record e join core.finding f on f.id=e.finding_id join core.analysis_job j on j.id=f.job_id where e.id=?",id);}
 @PreAuthorize("hasAnyRole(\'VIEWER\',\'ANALYST\',\'REVIEWER\',\'ADMIN\')")
 @GetMapping("/findings/{id}") public Map<String,Object> finding(@PathVariable UUID id,Authentication auth){return jdbc.queryForMap("select id,job_id,domain,finding_type,status,ST_AsGeoJSON(geometry)::json geometry,properties,valid_coverage,uncertainty,algorithm_id,algorithm_version,created_at from core.finding where id=?",id);}
 @PreAuthorize("hasAnyRole(\'VIEWER\',\'ANALYST\',\'REVIEWER\',\'ADMIN\')")
 @GetMapping("/areas/{areaId}/findings") public List<Map<String,Object>> areaFindings(@PathVariable UUID areaId,Authentication auth){return jdbc.queryForList("select f.id,f.domain,f.finding_type,f.status,ST_AsGeoJSON(f.geometry)::json geometry,f.properties,f.valid_coverage,f.uncertainty from core.finding f join core.analysis_job j on j.id=f.job_id where j.area_id=? order by f.created_at desc limit 100",areaId);}
}
