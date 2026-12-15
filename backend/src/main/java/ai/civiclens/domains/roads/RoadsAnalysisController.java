package ai.civiclens.domains.roads;

import ai.civiclens.jobs.JobService;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.Authentication;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;

import java.net.URI;
import java.time.LocalDate;
import java.time.ZoneOffset;
import java.time.temporal.ChronoUnit;
import java.util.*;

/** Road imagery jobs and versioned human reviews. */
@RestController
@RequestMapping("/api/v1/roads")
public class RoadsAnalysisController {
    private final JdbcTemplate jdbc;
    private final JobService jobs;
    private final ObjectMapper mapper;

    public RoadsAnalysisController(JdbcTemplate jdbc, JobService jobs, ObjectMapper mapper) {
        this.jdbc=jdbc; this.jobs=jobs; this.mapper=mapper;
    }

    @GetMapping("/areas")
    @PreAuthorize("hasAnyRole('VIEWER','ANALYST','REVIEWER','ADMIN')")
    public List<AreaView> areas(Authentication auth) {
        return jdbc.query("select id,name,ST_AsGeoJSON(boundary) from core.area_of_interest where created_by=? or ? order by created_at desc limit 100",
                (rs,n)->new AreaView(rs.getObject(1,UUID.class),rs.getString(2),readJson(rs.getString(3))),auth.getName(),admin(auth));
    }

    @GetMapping("/analyses")
    @PreAuthorize("hasAnyRole('VIEWER','ANALYST','REVIEWER','ADMIN')")
    public List<AnalysisListItem> analyses(@RequestParam UUID areaId, Authentication auth) {
        if(!Boolean.TRUE.equals(jdbc.queryForObject("select exists(select 1 from core.area_of_interest where id=? and (created_by=? or ?))",
                Boolean.class,areaId,auth.getName(),admin(auth))))throw new ResponseStatusException(HttpStatus.NOT_FOUND);
        return jdbc.query("select id,state,created_at from core.analysis_job where area_id=? and domain='roads' order by created_at desc limit 100",
                (rs,n)->new AnalysisListItem(rs.getObject(1,UUID.class),rs.getString(2),rs.getString(3)),areaId);
    }

    @PostMapping("/analyses")
    @PreAuthorize("hasAnyRole('ANALYST','ADMIN')")
    @Transactional
    public ResponseEntity<Accepted> submit(@RequestBody Request request, @RequestHeader("Idempotency-Key") String key,
            @RequestHeader(value="X-Correlation-ID",required=false) String correlation, Authentication auth) {
        validate(request, LocalDate.now(ZoneOffset.UTC));
        var areas=jdbc.query("""
            select ST_AsGeoJSON(boundary),ST_XMin(Box3D(boundary)),ST_YMin(Box3D(boundary)),
                   ST_XMax(Box3D(boundary)),ST_YMax(Box3D(boundary)) from core.area_of_interest
             where id=? and (created_by=? or ?)
            """, (rs,n)->new Area(readJson(rs.getString(1)),List.of(rs.getDouble(2),rs.getDouble(3),rs.getDouble(4),rs.getDouble(5))),
                request.areaId(),auth.getName(),admin(auth));
        if (areas.isEmpty()) throw new ResponseStatusException(HttpStatus.NOT_FOUND);
        Area area=areas.getFirst();
        if (area.bbox().get(2)-area.bbox().get(0)>0.5 || area.bbox().get(3)-area.bbox().get(1)>0.5)
            throw new IllegalArgumentException("Roads AOI must span at most 0.5 degrees in each direction");
        Map<String,Object> params=new LinkedHashMap<>();
        params.put("geometry",area.geometry()); params.put("bbox",area.bbox());
        params.put("startDate",request.startDate().toString()); params.put("endDate",request.endDate().toString());
        params.put("sourceMode",request.sourceMode()); params.put("maxImages",request.maxImages());
        String trace=correlation==null || correlation.isBlank()?UUID.randomUUID().toString():correlation;
        var receipt=jobs.submit("roads",request.areaId(),key,"roads-v1",params,trace);
        audit(auth,"roads.analysis.submitted",receipt.id().toString(),trace);
        String url="/api/v1/roads/analyses/"+receipt.id();
        return ResponseEntity.accepted().location(URI.create(url)).body(new Accepted(receipt.id(),receipt.state(),url,trace));
    }

    @GetMapping("/analyses/{jobId}")
    @PreAuthorize("hasAnyRole('VIEWER','ANALYST','REVIEWER','ADMIN')")
    public Analysis detail(@PathVariable UUID jobId, Authentication auth) {
        var jobsFound=jdbc.query("""
            select j.state,r.summary::text from core.analysis_job j join core.area_of_interest a on a.id=j.area_id
            left join roads.analysis_result r on r.job_id=j.id
            where j.id=? and j.domain='roads' and (a.created_by=? or ?)
            """,(rs,n)->new JobRow(rs.getString(1),readJson(rs.getString(2))),jobId,auth.getName(),admin(auth));
        if(jobsFound.isEmpty())throw new ResponseStatusException(HttpStatus.NOT_FOUND);
        var observations=jdbc.query("""
            select f.id,a.id,f.properties::text,r.status,r.candidates::text,r.version,r.reviewed_by,r.reviewed_at
              from core.finding f
              left join core.artifact a on a.storage_key=f.properties->>'image_artifact_key'
              left join roads.observation_review r on r.finding_id=f.id
             where f.job_id=? and f.domain='roads' order by f.created_at,f.id
            """,(rs,n)->new Observation(rs.getObject(1,UUID.class),rs.getObject(2,UUID.class),readJson(rs.getString(3)),
                rs.getString(4)==null?null:new Review(rs.getString(4),readJson(rs.getString(5)),rs.getInt(6),rs.getString(7),rs.getString(8))),jobId);
        return new Analysis(jobId,jobsFound.getFirst().state(),jobsFound.getFirst().summary(),observations);
    }

    @PutMapping("/observations/{findingId}/review")
    @PreAuthorize("hasAnyRole('REVIEWER','ADMIN')")
    @Transactional
    public Review review(@PathVariable UUID findingId,@RequestBody ReviewRequest request,Authentication auth) {
        validateReview(request);
        var found=jdbc.query("""
            select f.id from core.finding f join core.analysis_job j on j.id=f.job_id
            join core.area_of_interest a on a.id=j.area_id
            where f.id=? and f.domain='roads' and (a.created_by=? or ?) for update of f
            """,(rs,n)->rs.getObject(1,UUID.class),findingId,auth.getName(),admin(auth));
        if(found.isEmpty())throw new ResponseStatusException(HttpStatus.NOT_FOUND);
        var versions=jdbc.query("select version from roads.observation_review where finding_id=?",(rs,n)->rs.getInt(1),findingId);
        int version=versions.isEmpty()?0:versions.getFirst();
        if(version!=request.expectedVersion())throw new ResponseStatusException(HttpStatus.CONFLICT,"Review changed; reload before saving");
        String candidates=writeJson(request.candidates());
        jdbc.update("""
            insert into roads.observation_review(finding_id,status,candidates,version,reviewed_by) values(?,?,?::jsonb,?,?)
            on conflict(finding_id) do update set status=excluded.status,candidates=excluded.candidates,
              version=excluded.version,reviewed_by=excluded.reviewed_by,reviewed_at=now()
            """,findingId,request.status(),candidates,version+1,auth.getName());
        audit(auth,"roads.observation.reviewed",findingId.toString(),UUID.randomUUID().toString());
        return new Review(request.status(),readJson(candidates),version+1,auth.getName(),null);
    }

    static void validate(Request r,LocalDate today){
        if(r==null||r.areaId()==null||r.startDate()==null||r.endDate()==null||r.endDate().isBefore(r.startDate())
                ||r.endDate().isAfter(today)||ChronoUnit.DAYS.between(r.startDate(),r.endDate())>3650
                ||r.maxImages()<1||r.maxImages()>25||!Set.of("CACHE","LIVE").contains(Objects.toString(r.sourceMode(),"")))
            throw new IllegalArgumentException("Invalid Roads dates, source mode or image limit");
    }

    static void validateReview(ReviewRequest r){
        if(r==null||r.expectedVersion()<0||r.candidates()==null||r.candidates().size()>20
                ||!Set.of("CANDIDATE","NO_VISIBLE_DEFECT","UNCERTAIN","NOT_ROAD_SCENE").contains(Objects.toString(r.status(),""))
                ||("CANDIDATE".equals(r.status())!=!r.candidates().isEmpty()))
            throw new IllegalArgumentException("Invalid review status or candidates");
        for(Candidate c:r.candidates()){
            if(c==null||!Set.of("POTHOLE","CRACKING","SURFACE_DETERIORATION").contains(Objects.toString(c.type(),""))
                    ||c.box()==null||!c.box().valid()||(c.confidence()!=null&&(!Double.isFinite(c.confidence())||c.confidence()<0||c.confidence()>1)))
                throw new IllegalArgumentException("Invalid candidate type, normalized box or reviewer confidence");
        }
    }

    private boolean admin(Authentication auth){return auth.getAuthorities().stream().anyMatch(a->a.getAuthority().equals("ROLE_ADMIN"));}
    private void audit(Authentication auth,String action,String id,String trace){jdbc.update("insert into core.audit_event(id,actor_id,action,resource_type,resource_id,correlation_id) values(?,?,?,?,?,?)",UUID.randomUUID(),auth.getName(),action,"roads",id,trace);}
    private JsonNode readJson(String value){if(value==null)return null;try{return mapper.readTree(value);}catch(Exception e){throw new IllegalStateException("Invalid stored Roads JSON",e);}}
    private String writeJson(Object value){try{return mapper.writeValueAsString(value);}catch(Exception e){throw new IllegalArgumentException("Invalid review",e);}}

    public record Request(UUID areaId,LocalDate startDate,LocalDate endDate,String sourceMode,int maxImages) {}
    public record AreaView(UUID id,String name,JsonNode geometry) {}
    public record AnalysisListItem(UUID jobId,String state,String createdAt) {}
    public record Accepted(UUID jobId,String state,String statusUrl,String correlationId) {}
    public record Analysis(UUID jobId,String state,JsonNode summary,List<Observation> observations) {}
    public record Observation(UUID findingId,UUID artifactId,JsonNode observation,Review review) {}
    public record Review(String status,JsonNode candidates,int version,String reviewedBy,String reviewedAt) {}
    public record ReviewRequest(String status,List<Candidate> candidates,int expectedVersion) {}
    public record Candidate(String type,Box box,Double confidence) {}
    public record Box(double x,double y,double width,double height){boolean valid(){return Double.isFinite(x)&&Double.isFinite(y)&&Double.isFinite(width)&&Double.isFinite(height)&&x>=0&&y>=0&&width>0&&height>0&&x+width<=1&&y+height<=1;}}
    private record Area(JsonNode geometry,List<Double> bbox) {}
    private record JobRow(String state,JsonNode summary) {}
}
