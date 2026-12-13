package ai.civiclens.evidence;

import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.*;

import java.util.*;

@RestController
@RequestMapping("/api/v1")
public class EvidenceController {
    private final JdbcTemplate jdbc;
    public EvidenceController(JdbcTemplate jdbc) { this.jdbc = jdbc; }

    @PreAuthorize("hasAnyRole('VIEWER','ANALYST','REVIEWER','ADMIN')")
    @GetMapping("/evidence/{id}")
    public Map<String,Object> evidence(@PathVariable UUID id, Authentication auth,
            @RequestHeader(value="X-Correlation-ID",required=false) String correlation) {
        if (!authorized("select exists(select 1 from core.evidence_record e join core.finding f on f.id=e.finding_id join core.analysis_job j on j.id=f.job_id join core.area_of_interest a on a.id=j.area_id where e.id=? and (a.created_by=? or ?))",
                id, auth)) throw new ResourceNotFoundException();
        audit(auth,"evidence.read","evidence",id.toString(),correlation);
        return jdbc.queryForMap("select e.id,e.finding_id,e.artifact_id,e.source_observation_id,e.kind,e.sha256,e.details,e.created_at from core.evidence_record e where e.id=?", id);
    }

    @PreAuthorize("hasAnyRole('VIEWER','ANALYST','REVIEWER','ADMIN')")
    @GetMapping("/findings/{id}")
    public Map<String,Object> finding(@PathVariable UUID id, Authentication auth,
            @RequestHeader(value="X-Correlation-ID",required=false) String correlation) {
        if (!authorized("select exists(select 1 from core.finding f join core.analysis_job j on j.id=f.job_id join core.area_of_interest a on a.id=j.area_id where f.id=? and (a.created_by=? or ?))", id, auth))
            throw new ResourceNotFoundException();
        audit(auth,"finding.read","finding",id.toString(),correlation);
        Map<String,Object> result=jdbc.queryForMap("select f.id,f.job_id,f.domain,f.finding_type,f.status,ST_AsGeoJSON(f.geometry)::json geometry,f.properties finding_values,f.valid_coverage coverage,f.uncertainty,f.algorithm_id,f.algorithm_version,f.created_at from core.finding f where f.id=?", id);
        result.put("values",result.remove("finding_values"));
        result.put("provenance",jdbc.queryForList("""
                select e.id,e.kind,e.sha256,e.details,a.sha256 artifact_sha256,
                       s.provider source_provider,s.source_id,s.observed_at,s.license_id,s.attribution
                  from core.evidence_record e left join core.artifact a on a.id=e.artifact_id
                  left join core.source_observation s on s.id=e.source_observation_id where e.finding_id=?
                 order by e.created_at,e.id
                """,id));
        return result;
    }

    @PreAuthorize("hasAnyRole('VIEWER','ANALYST','REVIEWER','ADMIN')")
    @GetMapping("/areas/{areaId}/findings")
    public List<Map<String,Object>> areaFindings(@PathVariable UUID areaId, Authentication auth,
            @RequestHeader(value="X-Correlation-ID",required=false) String correlation) {
        if (!authorized("select exists(select 1 from core.area_of_interest a where a.id=? and (a.created_by=? or ?))", areaId, auth))
            throw new ResourceNotFoundException();
        audit(auth,"area.findings.read","area",areaId.toString(),correlation);
        return jdbc.queryForList("select f.id,f.domain,f.finding_type,f.status,ST_AsGeoJSON(f.geometry)::json geometry,f.properties,f.valid_coverage,f.uncertainty from core.finding f join core.analysis_job j on j.id=f.job_id where j.area_id=? order by f.created_at desc limit 100", areaId);
    }

    private boolean authorized(String sql, UUID id, Authentication auth) {
        return Boolean.TRUE.equals(jdbc.queryForObject(sql, Boolean.class, id, auth.getName(), isAdmin(auth)));
    }
    private boolean isAdmin(Authentication auth) { return auth.getAuthorities().stream().anyMatch(a -> a.getAuthority().equals("ROLE_ADMIN")); }
    private void audit(Authentication auth,String action,String type,String id,String correlation){jdbc.update("insert into core.audit_event(id,actor_id,action,resource_type,resource_id,correlation_id) values(?,?,?,?,?,?)",UUID.randomUUID(),auth.getName(),action,type,id,correlation==null?UUID.randomUUID().toString():correlation);}
    @ResponseStatus(org.springframework.http.HttpStatus.NOT_FOUND)
    public static class ResourceNotFoundException extends RuntimeException {}
}
