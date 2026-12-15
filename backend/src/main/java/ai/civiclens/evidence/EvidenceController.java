package ai.civiclens.evidence;

import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.*;
import com.fasterxml.jackson.databind.ObjectMapper;

import java.util.*;

@RestController
@RequestMapping("/api/v1")
public class EvidenceController {
    private final JdbcTemplate jdbc;
    private final ObjectMapper mapper;
    public EvidenceController(JdbcTemplate jdbc,ObjectMapper mapper) { this.jdbc = jdbc; this.mapper=mapper; }

    @PreAuthorize("hasAnyRole('VIEWER','ANALYST','REVIEWER','ADMIN')")
    @GetMapping("/evidence/{id}")
    public Map<String,Object> evidence(@PathVariable UUID id, Authentication auth,
            @RequestHeader(value="X-Correlation-ID",required=false) String correlation) {
        if (!authorized("select exists(select 1 from core.evidence_record e join core.finding f on f.id=e.finding_id join core.analysis_job j on j.id=f.job_id join core.area_of_interest a on a.id=j.area_id where e.id=? and (a.created_by=? or ?))",
                id, auth)) throw new ResourceNotFoundException();
        audit(auth,"evidence.read","evidence",id.toString(),correlation);
        Map<String,Object> result=jdbc.queryForMap("""
                select e.id,e.kind,e.sha256,e.details::text details,e.artifact_id \"artifactId\",
                       e.source_observation_id \"sourceObservationId\",s.observed_at \"observedAt\",
                       s.license_id license,s.attribution
                  from core.evidence_record e left join core.source_observation s on s.id=e.source_observation_id
                 where e.id=?
                """, id);
        parseJsonField(result,"details");
        return result;
    }

    @PreAuthorize("hasAnyRole('VIEWER','ANALYST','REVIEWER','ADMIN')")
    @GetMapping("/findings/{id}")
    public Map<String,Object> finding(@PathVariable UUID id, Authentication auth,
            @RequestHeader(value="X-Correlation-ID",required=false) String correlation) {
        if (!authorized("select exists(select 1 from core.finding f join core.analysis_job j on j.id=f.job_id join core.area_of_interest a on a.id=j.area_id where f.id=? and (a.created_by=? or ?))", id, auth))
            throw new ResourceNotFoundException();
        audit(auth,"finding.read","finding",id.toString(),correlation);
        Map<String,Object> result=jdbc.queryForMap("select f.id,f.job_id \"jobId\",f.domain,f.finding_type \"findingType\",f.status,ST_AsGeoJSON(f.geometry) geometry,f.properties::text \"findingValues\",f.valid_coverage coverage,f.uncertainty::text uncertainty,f.algorithm_id \"algorithmId\",f.algorithm_version \"algorithmVersion\",f.created_at \"createdAt\" from core.finding f where f.id=?", id);
        Object geometry=result.remove("geometry");
        if(geometry instanceof String geoJson)try{result.put("geometry",mapper.readTree(geoJson));}catch(Exception ex){throw new IllegalStateException("Stored finding geometry is invalid",ex);}else result.put("geometry",null);
        result.put("values",result.remove("findingValues"));
        parseJsonField(result,"values");
        parseJsonField(result,"uncertainty");
        List<Map<String,Object>> provenance=jdbc.queryForList("""
                select e.id \"evidenceId\",e.kind,e.sha256,e.details::text details,a.sha256 \"artifactSha256\",
                       coalesce(s.provider||':'||s.source_id,'artifact:'||a.id::text) source,
                       s.observed_at \"observedAt\",s.license_id license,s.attribution,
                       f.algorithm_id algorithm,f.algorithm_version version
                  from core.evidence_record e left join core.artifact a on a.id=e.artifact_id
                  left join core.source_observation s on s.id=e.source_observation_id
                  join core.finding f on f.id=e.finding_id where e.finding_id=?
                 order by e.created_at,e.id
                """,id);
        provenance.forEach(row->parseJsonField(row,"details"));
        result.put("provenance",provenance);
        return result;
    }

    @PreAuthorize("hasAnyRole('VIEWER','ANALYST','REVIEWER','ADMIN')")
    @GetMapping("/areas/{areaId}/findings")
    public Map<String,Object> areaFindings(@PathVariable UUID areaId, Authentication auth,
            @RequestHeader(value="X-Correlation-ID",required=false) String correlation) {
        if (!authorized("select exists(select 1 from core.area_of_interest a where a.id=? and (a.created_by=? or ?))", areaId, auth))
            throw new ResourceNotFoundException();
        audit(auth,"area.findings.read","area",areaId.toString(),correlation);
        List<Map<String,Object>> rows=jdbc.queryForList("select f.id,f.domain,f.finding_type,f.status,ST_AsGeoJSON(f.geometry) geometry,f.valid_coverage,f.uncertainty::text uncertainty from core.finding f join core.analysis_job j on j.id=f.job_id where j.area_id=? order by f.created_at desc limit 100", areaId);
        List<Map<String,Object>> features=new ArrayList<>();
        for(Map<String,Object> row:rows){parseJsonField(row,"uncertainty");Map<String,Object> props=new LinkedHashMap<>();props.put("domain",row.get("domain"));props.put("findingType",row.get("finding_type"));props.put("status",row.get("status"));props.put("coverage",row.get("valid_coverage"));props.put("uncertainty",row.get("uncertainty"));Object rawGeometry=row.get("geometry");Object geo=null;if(rawGeometry instanceof String json)try{geo=mapper.readTree(json);}catch(Exception ex){throw new IllegalStateException("Stored finding geometry is invalid",ex);}Map<String,Object> feature=new LinkedHashMap<>();feature.put("type","Feature");feature.put("id",row.get("id").toString());feature.put("geometry",geo);feature.put("properties",props);features.add(feature);}
        return Map.of("type","FeatureCollection","features",features);
    }

    private void parseJsonField(Map<String,Object> row,String key) {
        Object value=row.get(key);
        if(value instanceof String json) {
            try { row.put(key,mapper.readTree(json)); }
            catch(Exception ex) { throw new IllegalStateException("Stored JSON field is invalid: "+key,ex); }
        }
    }

    private boolean authorized(String sql, UUID id, Authentication auth) {
        return Boolean.TRUE.equals(jdbc.queryForObject(sql, Boolean.class, id, auth.getName(), isAdmin(auth)));
    }
    private boolean isAdmin(Authentication auth) { return auth.getAuthorities().stream().anyMatch(a -> a.getAuthority().equals("ROLE_ADMIN")); }
    private void audit(Authentication auth,String action,String type,String id,String correlation){jdbc.update("insert into core.audit_event(id,actor_id,action,resource_type,resource_id,correlation_id) values(?,?,?,?,?,?)",UUID.randomUUID(),auth.getName(),action,type,id,correlation==null?UUID.randomUUID().toString():correlation);}
    @ResponseStatus(org.springframework.http.HttpStatus.NOT_FOUND)
    public static class ResourceNotFoundException extends RuntimeException {}
}
