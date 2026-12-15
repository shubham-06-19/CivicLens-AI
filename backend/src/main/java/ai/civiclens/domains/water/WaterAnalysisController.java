package ai.civiclens.domains.water;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.validation.Valid;
import jakarta.validation.constraints.DecimalMax;
import jakarta.validation.constraints.DecimalMin;
import jakarta.validation.constraints.NotNull;
import org.springframework.http.ResponseEntity;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.http.HttpStatus;

import java.net.URI;
import java.time.LocalDate;
import java.util.*;

/** Water-owned API facade. Core job state and shared artifact ACLs remain owned by foundation. */
@RestController
@RequestMapping("/api/v1/water")
public class WaterAnalysisController {
    private final JdbcTemplate jdbc;
    private final ai.civiclens.jobs.JobService jobs;
    private final ObjectMapper mapper;

    public WaterAnalysisController(JdbcTemplate jdbc, ai.civiclens.jobs.JobService jobs, ObjectMapper mapper) {
        this.jdbc = jdbc; this.jobs = jobs; this.mapper = mapper;
    }

    @GetMapping("/areas")
    @PreAuthorize("hasAnyRole('VIEWER','ANALYST','ADMIN')")
    public List<Area> areas(Authentication auth) {
        return jdbc.query("select id,name,ST_AsGeoJSON(boundary) from core.area_of_interest where created_by=? or ? order by created_at desc",
                (rs, row) -> new Area(rs.getObject(1, UUID.class), rs.getString(2), readJson(rs.getString(3))),
                auth.getName(), isAdmin(auth));
    }

    @PostMapping("/analysis-requests")
    @PreAuthorize("hasAnyRole('ANALYST','ADMIN')")
    public ResponseEntity<Accepted> submit(@Valid @RequestBody Request request,
            @RequestHeader("Idempotency-Key") String key,
            @RequestHeader(value="X-Correlation-ID", required=false) String correlation, Authentication auth) {
        validateDateRange(request.startDate(), request.endDate());
        AreaData area;
        try {
            Map<String,Object> row=jdbc.queryForMap("select ST_AsGeoJSON(boundary) geometry,ST_XMin(Box3D(boundary)) west,ST_YMin(Box3D(boundary)) south,ST_XMax(Box3D(boundary)) east,ST_YMax(Box3D(boundary)) north from core.area_of_interest where id=? and (created_by=? or ?)",
                    request.areaId(), auth.getName(), isAdmin(auth));
            area=new AreaData(mapper.readTree((String)row.get("geometry")),List.of(((Number)row.get("west")).doubleValue(),((Number)row.get("south")).doubleValue(),((Number)row.get("east")).doubleValue(),((Number)row.get("north")).doubleValue()));
        } catch (org.springframework.dao.EmptyResultDataAccessException ex) { throw new ResponseStatusException(HttpStatus.NOT_FOUND); }
        catch (Exception ex) { throw new IllegalArgumentException("AOI geometry could not be read", ex); }
        var params = new LinkedHashMap<String,Object>();
        params.put("geometry", area.geometry()); params.put("bbox", area.bbox());
        params.put("startDate", request.startDate().toString()); params.put("endDate", request.endDate().toString());
        params.put("threshold", request.threshold()); params.put("maxCloudCover", request.maxCloudCover());
        params.put("maxScenes", 50);
        String requestCorrelation = correlation == null ? UUID.randomUUID().toString() : correlation;
        var receipt = jobs.submit("water", request.areaId(), key, "water-v1", params, requestCorrelation);
        jdbc.update("insert into water.analysis_request(job_id,area_id,start_date,end_date,threshold,max_cloud_cover,created_by) values(?,?,?,?,?,?,?) on conflict(job_id) do nothing",
                receipt.id(), request.areaId(), request.startDate(), request.endDate(), request.threshold(), request.maxCloudCover(), auth.getName());
        audit(auth,"water.analysis.submitted","water.analysis_request",receipt.id().toString(),requestCorrelation);
        return ResponseEntity.accepted().location(URI.create("/api/v1/water/analysis-requests/"+receipt.id()))
                .body(new Accepted(receipt.id(), receipt.state(), "/api/v1/water/analysis-requests/"+receipt.id(), requestCorrelation));
    }

    @GetMapping("/analysis-requests")
    @PreAuthorize("hasAnyRole('VIEWER','ANALYST','REVIEWER','ADMIN')")
    public List<Analysis> list(@RequestParam UUID areaId, Authentication auth) {
        requireArea(areaId,auth);
        return jdbc.query("select r.job_id,j.state,r.start_date,r.end_date,r.threshold,r.max_cloud_cover,wr.summary::text,wr.comparison::text from water.analysis_request r join core.analysis_job j on j.id=r.job_id left join water.analysis_result wr on wr.job_id=r.job_id where r.area_id=? order by r.created_at desc limit 100",
                (rs,row)->analysis(rs.getObject(1,UUID.class),rs.getString(2),rs.getObject(3,LocalDate.class),rs.getObject(4,LocalDate.class),rs.getDouble(5),rs.getDouble(6),rs.getString(7),rs.getString(8)),areaId);
    }

    @GetMapping("/analysis-requests/{jobId}")
    @PreAuthorize("hasAnyRole('VIEWER','ANALYST','REVIEWER','ADMIN')")
    public Analysis detail(@PathVariable UUID jobId, Authentication auth) {
        try {
            Map<String,Object> row=jdbc.queryForMap("select r.area_id,j.state,r.start_date::text start_date,r.end_date::text end_date,r.threshold,r.max_cloud_cover,wr.summary::text,wr.comparison::text from water.analysis_request r join core.analysis_job j on j.id=r.job_id left join water.analysis_result wr on wr.job_id=r.job_id where r.job_id=?",jobId);
            requireArea((UUID)row.get("area_id"),auth);
            return analysis(jobId,(String)row.get("state"),LocalDate.parse((String)row.get("start_date")),LocalDate.parse((String)row.get("end_date")),
                    ((Number)row.get("threshold")).doubleValue(),((Number)row.get("max_cloud_cover")).doubleValue(),
                    (String)row.get("summary"),(String)row.get("comparison"));
        } catch (org.springframework.dao.EmptyResultDataAccessException ex) { throw new ResponseStatusException(HttpStatus.NOT_FOUND); }
    }

    private Analysis analysis(UUID job, String state, LocalDate start, LocalDate end, double threshold, double cloud, String summary, String comparison) {
        List<Map<String,Object>> artifacts=jdbc.query("select a.id,regexp_replace(a.storage_key,'^.*/',''),a.media_type from core.artifact a join core.analysis_job_artifact ja on ja.artifact_id=a.id where ja.job_id=? order by a.storage_key",(rs,row)->Map.of("id",rs.getObject(1,UUID.class),"name",rs.getString(2),"mediaType",rs.getString(3)),job);
        return new Analysis(job,state,start,end,threshold,cloud,readTreeOrNull(summary),readTreeOrNull(comparison),artifacts);
    }
    private JsonNode readJson(String value){try{return mapper.readTree(value);}catch(Exception ex){throw new IllegalStateException(ex);}}
    private JsonNode readTreeOrNull(String value){if(value==null)return null;try{return mapper.readTree(value);}catch(Exception ex){throw new IllegalStateException(ex);}}
    static void validateDateRange(LocalDate start,LocalDate end){if(end.isBefore(start)||end.isAfter(start.plusDays(730)))throw new IllegalArgumentException("Date range must be ordered and no longer than two years");}
    private void requireArea(UUID id,Authentication auth){if(!Boolean.TRUE.equals(jdbc.queryForObject("select exists(select 1 from core.area_of_interest where id=? and (created_by=? or ?))",Boolean.class,id,auth.getName(),isAdmin(auth))))throw new ResponseStatusException(HttpStatus.NOT_FOUND);}
    private boolean isAdmin(Authentication auth){return auth.getAuthorities().stream().anyMatch(a->a.getAuthority().equals("ROLE_ADMIN"));}
    private void audit(Authentication auth,String action,String type,String id,String correlation){jdbc.update("insert into core.audit_event(id,actor_id,action,resource_type,resource_id,correlation_id) values(?,?,?,?,?,?)",UUID.randomUUID(),auth.getName(),action,type,id,correlation);}

    public record Request(@NotNull UUID areaId,@NotNull LocalDate startDate,@NotNull LocalDate endDate,
                          @DecimalMin("-1.0") @DecimalMax("1.0") Double threshold,
                          @DecimalMin("0.0") @DecimalMax("100.0") Double maxCloudCover) {
        public Request { if(threshold==null)threshold=0.0;if(maxCloudCover==null)maxCloudCover=20.0; }
    }
    public record Area(UUID id,String name,JsonNode geometry){}
    public record Accepted(UUID jobId,String state,String statusUrl,String correlationId){}
    public record Analysis(UUID jobId,String state,LocalDate startDate,LocalDate endDate,double threshold,double maxCloudCover,
                           JsonNode summary,JsonNode comparison,List<Map<String,Object>> artifacts){}
    private record AreaData(JsonNode geometry,List<Double> bbox){}
}
