package ai.civiclens.domains.development;

import ai.civiclens.jobs.JobService;
import ai.civiclens.artifacts.ArtifactStore;
import javax.imageio.ImageIO;
import javax.imageio.ImageReader;
import javax.imageio.stream.ImageInputStream;
import java.awt.image.BufferedImage;
import java.io.*;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.http.*;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.Authentication;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;
import java.time.*;
import java.util.*;

@RestController
@RequestMapping("/api/v1/development")
@PreAuthorize("hasAnyRole('VIEWER','ANALYST','REVIEWER','ADMIN')")
public class DevelopmentController {
    private final JdbcTemplate db; private final JobService jobs; private final ObjectMapper json;
    private final ArtifactStore artifacts;
    public DevelopmentController(JdbcTemplate db,JobService jobs,ObjectMapper json,ArtifactStore artifacts){
        this.db=db;this.jobs=jobs;this.json=json;this.artifacts=artifacts;
    }
    public record ProjectRequest(UUID areaId,String name) {}
    public record SiteRequest(String name,Double longitude,Double latitude) {}
    public record AnalysisRequest(UUID projectId,UUID siteId,LocalDate baselineDate,LocalDate eventDate,Double threshold,Double maxCloudCover,UUID milestoneId) {}
    public record MilestoneRequest(String name,LocalDate targetDate,String notes) {}
    public record Milestone(UUID id,String name,int version,LocalDate targetDate,String notes) {}
    public record ReviewRequest(String status,String notes,UUID photoArtifactId,int expectedVersion) {}
    public record Project(UUID id,UUID areaId,String name) {}
    public record Site(UUID id,String name,double longitude,double latitude) {}
    private record Area(JsonNode geometry,List<Double> bbox) {}

    @GetMapping("/areas")
    public List<Map<String,Object>> areas(Authentication auth){
        return db.query("select id,name from core.area_of_interest where created_by=? or ? order by created_at desc limit 100",
            (r,n)->Map.of("id",r.getObject(1,UUID.class),"name",r.getString(2)),auth.getName(),admin(auth));
    }
    @GetMapping("/projects")
    public List<Project> projects(Authentication auth){
        return db.query("""
            select p.id,p.area_id,p.name from development.project p join core.area_of_interest a on a.id=p.area_id
            where a.created_by=? or ? order by p.created_at desc limit 100
            """,(r,n)->new Project(r.getObject(1,UUID.class),r.getObject(2,UUID.class),r.getString(3)),auth.getName(),admin(auth));
    }
    @PostMapping("/projects") @PreAuthorize("hasAnyRole('ANALYST','ADMIN')") @Transactional
    public Project createProject(@RequestBody ProjectRequest request,Authentication auth){
        if(request==null)throw new IllegalArgumentException("Project is required");
        name(request.name()); area(request.areaId(),auth);
        UUID id=UUID.randomUUID();
        db.update("insert into development.project(id,area_id,name,created_by) values(?,?,?,?)",id,request.areaId(),request.name().trim(),auth.getName());
        audit(auth,"development.project.created",id);return new Project(id,request.areaId(),request.name().trim());
    }
    @GetMapping("/projects/{id}/sites")
    public List<Site> sites(@PathVariable UUID id,Authentication auth){
        project(id,auth);
        return db.query("select id,name,ST_X(location),ST_Y(location) from development.site where project_id=? order by created_at limit 100",
            (r,n)->new Site(r.getObject(1,UUID.class),r.getString(2),r.getDouble(3),r.getDouble(4)),id);
    }
    @PostMapping("/projects/{id}/sites") @PreAuthorize("hasAnyRole('ANALYST','ADMIN')") @Transactional
    public Site createSite(@PathVariable UUID id,@RequestBody SiteRequest request,Authentication auth){
        Project p=project(id,auth);
        if(request==null||request.longitude()==null||request.latitude()==null||!Double.isFinite(request.longitude())||!Double.isFinite(request.latitude())||
            Math.abs(request.longitude())>180||Math.abs(request.latitude())>90)throw new IllegalArgumentException("Invalid site coordinates");
        name(request.name());
        boolean inside=Boolean.TRUE.equals(db.queryForObject("""
            select ST_Covers(boundary,ST_SetSRID(ST_MakePoint(?,?),4326)) from core.area_of_interest where id=?
            """,Boolean.class,request.longitude(),request.latitude(),p.areaId()));
        if(!inside)throw new IllegalArgumentException("Site must be inside the project area");
        UUID site=UUID.randomUUID();
        db.update("insert into development.site(id,project_id,name,location) values(?,?,?,ST_SetSRID(ST_MakePoint(?,?),4326))",
            site,id,request.name().trim(),request.longitude(),request.latitude());
        audit(auth,"development.site.created",site);
        return new Site(site,request.name().trim(),request.longitude(),request.latitude());
    }
    @GetMapping("/projects/{id}/milestones")
    public List<Milestone> milestones(@PathVariable UUID id,Authentication auth){
        project(id,auth);
        return db.query("select id,name,version,target_date,notes from development.milestone where project_id=? order by name,version desc",
            (r,n)->new Milestone(r.getObject(1,UUID.class),r.getString(2),r.getInt(3),r.getObject(4,LocalDate.class),r.getString(5)),id);
    }
    @PostMapping("/projects/{id}/milestones") @PreAuthorize("hasAnyRole('ANALYST','ADMIN')") @Transactional
    public Milestone addMilestone(@PathVariable UUID id,@RequestBody MilestoneRequest request,Authentication auth){
        project(id,auth);
        if(request==null||request.targetDate()==null||request.notes()==null||request.notes().length()>1000)
            throw new IllegalArgumentException("Invalid declared milestone");
        name(request.name());
        // Serialize version allocation per project.
        db.queryForObject("select id from development.project where id=? for update",UUID.class,id);
        int version=db.queryForObject("select coalesce(max(version),0)+1 from development.milestone where project_id=? and name=?",
            Integer.class,id,request.name().trim());
        UUID key=UUID.randomUUID();
        db.update("insert into development.milestone(id,project_id,name,version,target_date,notes,created_by) values(?,?,?,?,?,?,?)",
            key,id,request.name().trim(),version,request.targetDate(),request.notes(),auth.getName());
        audit(auth,"development.milestone.created",key);
        return new Milestone(key,request.name().trim(),version,request.targetDate(),request.notes());
    }

    @PostMapping("/analyses") @PreAuthorize("hasAnyRole('ANALYST','ADMIN')") @Transactional
    public ResponseEntity<Map<String,Object>> submit(@RequestBody AnalysisRequest request,@RequestHeader("Idempotency-Key") String key,Authentication auth){
        validate(request,LocalDate.now(ZoneOffset.UTC));
        Project p=project(request.projectId(),auth); Area a=area(p.areaId(),auth);
        if(a.bbox().get(2)-a.bbox().get(0)>0.2||a.bbox().get(3)-a.bbox().get(1)>0.2)
            throw new IllegalArgumentException("AOI must span at most 0.2 degrees per direction");
        if(request.siteId()!=null&&!Boolean.TRUE.equals(db.queryForObject(
            "select exists(select 1 from development.site where id=? and project_id=?)",Boolean.class,request.siteId(),p.id())))
            throw new ResponseStatusException(HttpStatus.NOT_FOUND);
        if(request.milestoneId()!=null&&!Boolean.TRUE.equals(db.queryForObject(
            "select exists(select 1 from development.milestone where id=? and project_id=?)",Boolean.class,request.milestoneId(),p.id())))
            throw new ResponseStatusException(HttpStatus.NOT_FOUND);
        double threshold=request.threshold()==null?0.1:request.threshold(), cloud=request.maxCloudCover()==null?20:request.maxCloudCover();
        Map<String,Object> params=new LinkedHashMap<>();
        params.put("geometry",a.geometry());params.put("bbox",a.bbox());params.put("projectId",p.id().toString());
        if(request.siteId()!=null)params.put("siteId",request.siteId().toString());
        if(request.milestoneId()!=null)params.put("milestoneId",request.milestoneId().toString());
        params.put("baselineDate",request.baselineDate().toString());params.put("eventDate",request.eventDate().toString());
        params.put("threshold",threshold);params.put("maxCloudCover",cloud);
        String correlation=UUID.randomUUID().toString();
        var job=jobs.submit("development",p.areaId(),key,"development-v1",params,correlation);
        db.update("""
            insert into development.analysis_request(job_id,project_id,site_id,milestone_id,baseline_date,event_date,threshold)
            values(?,?,?,?,?,?,?) on conflict(job_id) do nothing
            """,job.id(),p.id(),request.siteId(),request.milestoneId(),request.baselineDate(),request.eventDate(),threshold);
        audit(auth,"development.analysis.submitted",job.id());
        return ResponseEntity.accepted().body(Map.of("jobId",job.id(),"state",job.state(),"statusUrl","/api/v1/development/analyses/"+job.id()));
    }
    @GetMapping("/projects/{id}/analyses")
    public List<Map<String,Object>> analyses(@PathVariable UUID id,Authentication auth){
        project(id,auth);
        return db.query("""
            select r.job_id,j.state,r.baseline_date,r.event_date from development.analysis_request r
            join core.analysis_job j on j.id=r.job_id where r.project_id=? order by r.created_at desc limit 100
            """,(r,n)->Map.of("jobId",r.getObject(1,UUID.class),"state",r.getString(2),"baselineDate",r.getDate(3).toString(),"eventDate",r.getDate(4).toString()),id);
    }
    @GetMapping("/analyses/{id}")
    public Map<String,Object> detail(@PathVariable UUID id,Authentication auth){
        requireJob(id,auth);
        var rows=db.query("""
            select j.state,r.summary::text from core.analysis_job j left join development.analysis_result r on r.job_id=j.id where j.id=?
            """,(r,n)->{Map<String,Object> m=new LinkedHashMap<>();m.put("state",r.getString(1));m.put("summary",read(r.getString(2)));return m;},id);
        Map<String,Object> result=new LinkedHashMap<>(rows.getFirst());result.put("jobId",id);
        result.put("artifacts",db.query("""
            select a.id,regexp_replace(a.storage_key,'^.*/',''),a.media_type from core.artifact a
            join core.analysis_job_artifact ja on ja.artifact_id=a.id where ja.job_id=? order by a.storage_key
            """,(r,n)->Map.of("id",r.getObject(1,UUID.class),"name",r.getString(2),"mediaType",r.getString(3)),id));
        var milestones=db.query("""
            select m.id,m.name,m.version,m.target_date,m.notes,r.baseline_date,r.event_date
            from development.analysis_request r join development.milestone m on m.id=r.milestone_id where r.job_id=?
            """,(r,n)->{
                LocalDate target=r.getObject(4,LocalDate.class), start=r.getObject(6,LocalDate.class), end=r.getObject(7,LocalDate.class);
                return Map.of("id",r.getObject(1,UUID.class),"name",r.getString(2),"version",r.getInt(3),"targetDate",target,
                    "notes",r.getString(5),"timing",target.isBefore(start)?"BEFORE_BASELINE":target.isAfter(end)?"AFTER_OBSERVATION":"WITHIN_INTERVAL");
            },id);
        result.put("milestone",milestones.isEmpty()?null:milestones.getFirst());
        result.put("photos",db.query("select artifact_id,attribution,authorized_by from development.site_photo where job_id=? order by created_at",
            (r,n)->Map.of("artifactId",r.getObject(1,UUID.class),"attribution",r.getString(2),"authorizedBy",r.getString(3)),id));
        result.put("reviews",db.query("""
            select status,notes,photo_artifact_id,version,reviewed_by,reviewed_at from development.review where job_id=?
            """,(r,n)->{Map<String,Object> m=new LinkedHashMap<>();m.put("status",r.getString(1));m.put("notes",r.getString(2));
                m.put("photoArtifactId",r.getObject(3,UUID.class));m.put("version",r.getInt(4));m.put("reviewedBy",r.getString(5));m.put("reviewedAt",r.getString(6));return m;},id));
        return result;
    }
    /** Attach an authorized, metadata-stripped site photograph to this analysis. */
    @PostMapping(value="/analyses/{id}/photos",consumes="application/octet-stream")
    @PreAuthorize("hasAnyRole('ANALYST','REVIEWER','ADMIN')") @Transactional
    public Map<String,Object> photo(@PathVariable UUID id,
            @RequestHeader("X-Photo-Authorized") boolean authorized,
            @RequestHeader("X-Photo-Attribution") String attribution,
            InputStream input,Authentication auth) throws Exception {
        requireJob(id,auth);
        if(!Boolean.TRUE.equals(db.queryForObject("select exists(select 1 from development.analysis_result where job_id=?)",Boolean.class,id)))
            throw new ResponseStatusException(HttpStatus.CONFLICT);
        if(attribution==null||attribution.length()>1200)throw new IllegalArgumentException("Invalid photo attribution");
        attribution=java.net.URLDecoder.decode(attribution,java.nio.charset.StandardCharsets.UTF_8);
        if(!authorized||attribution.isBlank()||attribution.length()>300)
            throw new IllegalArgumentException("Photo authorization and attribution are required");
        byte[] image=sanitizePhoto(input.readNBytes(MAX_PHOTO_BYTES+1));
        var stored=artifacts.put(id.toString(),"development","site-photo.jpg","image/jpeg",
            new ByteArrayInputStream(image),MAX_PHOTO_BYTES);
        UUID artifact=UUID.randomUUID();
        db.update("insert into core.artifact(id,storage_key,sha256,byte_size,media_type,domain,created_by) values(?,?,?,?,?,'development',?)",
            artifact,stored.storageKey(),stored.sha256(),stored.byteSize(),stored.mediaType(),auth.getName());
        db.update("insert into core.analysis_job_artifact(job_id,artifact_id) values(?,?)",id,artifact);
        db.update("insert into development.site_photo(artifact_id,job_id,attribution,authorized_by) values(?,?,?,?)",
            artifact,id,attribution.trim(),auth.getName());
        audit(auth,"development.photo.attached",artifact);
        return Map.of("artifactId",artifact);
    }

    static final int MAX_PHOTO_BYTES=5*1024*1024;
    static byte[] sanitizePhoto(byte[] bytes) {
        if(bytes.length==0||bytes.length>MAX_PHOTO_BYTES)throw new IllegalArgumentException("Photo exceeds 5 MiB or is empty");
        try(ImageInputStream in=ImageIO.createImageInputStream(new ByteArrayInputStream(bytes))) {
            Iterator<ImageReader> readers=ImageIO.getImageReaders(in);
            if(!readers.hasNext())throw new IllegalArgumentException("Photo must be JPEG or PNG");
            ImageReader reader=readers.next();
            try {
                reader.setInput(in,true,true);
                if(!Set.of("JPEG","JPG","PNG").contains(reader.getFormatName().toUpperCase(Locale.ROOT)))
                    throw new IllegalArgumentException("Photo must be JPEG or PNG");
                int w=reader.getWidth(0),h=reader.getHeight(0);
                if(w<32||h<32||(long)w*h>16_000_000)throw new IllegalArgumentException("Invalid photo dimensions");
                BufferedImage original=reader.read(0),clean=new BufferedImage(w,h,BufferedImage.TYPE_INT_RGB);
                var graphics=clean.createGraphics();
                try { graphics.drawImage(original,0,0,null); } finally { graphics.dispose(); }
                var out=new ByteArrayOutputStream();
                if(!ImageIO.write(clean,"jpeg",out)||out.size()>MAX_PHOTO_BYTES)
                    throw new IllegalArgumentException("Normalized photo exceeds size limit");
                return out.toByteArray();
            } finally { reader.dispose(); }
        } catch(IOException ex) { throw new IllegalArgumentException("Photo is corrupt"); }
    }

    @PutMapping("/analyses/{id}/review") @PreAuthorize("hasAnyRole('REVIEWER','ADMIN')") @Transactional
    public Map<String,Object> review(@PathVariable UUID id,@RequestBody ReviewRequest request,Authentication auth){
        if(request==null||!Set.of("CANDIDATE","NO_VISIBLE_CHANGE","UNCERTAIN").contains(Objects.toString(request.status(),""))
            ||request.notes()==null||request.notes().length()>1000||request.expectedVersion()<0)
            throw new IllegalArgumentException("Invalid review");
        requireJob(id,auth);
        // Serialize reviews on the request row and require a completed result.
        var rows=db.query("select job_id from development.analysis_result where job_id=? for update",(r,n)->r.getObject(1,UUID.class),id);
        if(rows.isEmpty())throw new ResponseStatusException(HttpStatus.CONFLICT);
        var versions=db.query("select version from development.review where job_id=?",(r,n)->r.getInt(1),id);
        int version=versions.isEmpty()?0:versions.getFirst();
        if(version!=request.expectedVersion())throw new ResponseStatusException(HttpStatus.CONFLICT);
        if(request.photoArtifactId()!=null&&!Boolean.TRUE.equals(db.queryForObject("""
            select exists(select 1 from core.artifact a join core.analysis_job_artifact ja on ja.artifact_id=a.id
            join development.site_photo p on p.artifact_id=a.id and p.job_id=ja.job_id
            where p.job_id=? and a.id=? and a.media_type='image/jpeg' )
            """,Boolean.class,id,request.photoArtifactId())))throw new ResponseStatusException(HttpStatus.NOT_FOUND);
        db.update("""
            insert into development.review(job_id,status,notes,photo_artifact_id,version,reviewed_by) values(?,?,?,?,?,?)
            on conflict(job_id) do update set status=excluded.status,notes=excluded.notes,photo_artifact_id=excluded.photo_artifact_id,
              version=excluded.version,reviewed_by=excluded.reviewed_by,reviewed_at=now()
            """,id,request.status(),request.notes(),request.photoArtifactId(),version+1,auth.getName());
        audit(auth,"development.analysis.reviewed",id);return Map.of("version",version+1,"status",request.status());
    }
    static void validate(AnalysisRequest r,LocalDate today){
        if(r==null||r.projectId()==null||r.baselineDate()==null||r.eventDate()==null||
            !r.baselineDate().isBefore(r.eventDate())||r.eventDate().isAfter(today)||
            r.eventDate().isAfter(r.baselineDate().plusDays(1826))||
            (r.threshold()!=null&&(!Double.isFinite(r.threshold())||r.threshold()<=0||r.threshold()>1))||
            (r.maxCloudCover()!=null&&(!Double.isFinite(r.maxCloudCover())||r.maxCloudCover()<0||r.maxCloudCover()>100)))
            throw new IllegalArgumentException("Invalid Development dates or thresholds");
    }
    private void name(String name){if(name==null||name.isBlank()||name.trim().length()>160)throw new IllegalArgumentException("Name must contain 1–160 characters");}
    private Area area(UUID id,Authentication auth){
        var rows=db.query("""
            select ST_AsGeoJSON(boundary),ST_XMin(Box3D(boundary)),ST_YMin(Box3D(boundary)),
            ST_XMax(Box3D(boundary)),ST_YMax(Box3D(boundary)) from core.area_of_interest
            where id=? and (created_by=? or ?)
            """,(r,n)->new Area(read(r.getString(1)),List.of(r.getDouble(2),r.getDouble(3),r.getDouble(4),r.getDouble(5))),id,auth.getName(),admin(auth));
        if(rows.isEmpty())throw new ResponseStatusException(HttpStatus.NOT_FOUND);return rows.getFirst();
    }
    private Project project(UUID id,Authentication auth){
        var rows=db.query("""
            select p.id,p.area_id,p.name from development.project p join core.area_of_interest a on a.id=p.area_id
            where p.id=? and (a.created_by=? or ?)
            """,(r,n)->new Project(r.getObject(1,UUID.class),r.getObject(2,UUID.class),r.getString(3)),id,auth.getName(),admin(auth));
        if(rows.isEmpty())throw new ResponseStatusException(HttpStatus.NOT_FOUND);return rows.getFirst();
    }
    private void requireJob(UUID id,Authentication auth){
        if(!Boolean.TRUE.equals(db.queryForObject("""
            select exists(select 1 from development.analysis_request r join core.analysis_job j on j.id=r.job_id
            join core.area_of_interest a on a.id=j.area_id where r.job_id=? and j.domain='development' and (a.created_by=? or ?))
            """,Boolean.class,id,auth.getName(),admin(auth))))throw new ResponseStatusException(HttpStatus.NOT_FOUND);
    }
    private boolean admin(Authentication auth){return auth.getAuthorities().stream().anyMatch(a->a.getAuthority().equals("ROLE_ADMIN"));}
    private JsonNode read(String s){if(s==null)return null;try{return json.readTree(s);}catch(Exception e){throw new IllegalStateException(e);}}
    private void audit(Authentication auth,String action,UUID id){
        db.update("insert into core.audit_event(id,actor_id,action,resource_type,resource_id,correlation_id) values(?,?,?,?,?,?)",
            UUID.randomUUID(),auth.getName(),action,"development",id.toString(),UUID.randomUUID().toString());
    }
}
