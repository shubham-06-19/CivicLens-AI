package ai.civiclens.domains.sanitation;

import ai.civiclens.artifacts.ArtifactStore;
import ai.civiclens.jobs.JobService;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.http.*;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.Authentication;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;

import javax.imageio.ImageIO;
import javax.imageio.ImageReader;
import java.awt.image.BufferedImage;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.time.*;
import java.util.*;

/** Authorized, location-scoped sanitation observations and append-only reviews. */
@RestController
@RequestMapping("/api/v1/sanitation")
public class SanitationController {
    private final JdbcTemplate db;
    private final JobService jobs;
    private final ArtifactStore store;
    private final ObjectMapper json;
    private final String key;
    public SanitationController(JdbcTemplate db, JobService jobs, ArtifactStore store, ObjectMapper json,
            @org.springframework.beans.factory.annotation.Value("${SANITATION_SUBMISSION_KEY:}") String key) {
        this.db=db; this.jobs=jobs; this.store=store; this.json=json; this.key=key;
    }

    @GetMapping("/areas") @PreAuthorize("hasAnyRole('VIEWER','ANALYST','REVIEWER','ADMIN')")
    public List<Map<String,Object>> areas(Authentication a) {
        return db.query("""
          select a.id,a.name,ST_AsGeoJSON(a.boundary) from core.area_of_interest a
          where a.created_by=? or ? or exists(select 1 from sanitation.area_reviewer r where r.area_id=a.id and r.subject=?)
          order by a.created_at desc limit 100
          """,(r,n)->Map.of("id",r.getObject(1,UUID.class),"name",r.getString(2),"geometry",tree(r.getString(3))),
          a.getName(),admin(a),a.getName());
    }

    @PostMapping("/areas/{id}/reviewers") @PreAuthorize("hasAnyRole('ANALYST','ADMIN')") @Transactional
    public void grant(@PathVariable UUID id,@RequestBody Grant request,Authentication a) {
        requireArea(id,a,true);
        String subject=text(request==null?null:request.subject(),200,"Reviewer subject");
        db.update("insert into sanitation.area_reviewer(area_id,subject) values(?,?) on conflict do nothing",id,subject);
        audit(a,"sanitation.reviewer.granted",id);
    }

    @PostMapping("/analyses") @PreAuthorize("hasAnyRole('ANALYST','ADMIN')") @Transactional
    public ResponseEntity<Map<String,Object>> search(@RequestBody Search request,@RequestHeader("Idempotency-Key") String idempotency,Authentication a) throws Exception {
        if(request==null || request.areaId()==null || request.startDate()==null || request.endDate()==null
            || request.endDate().isBefore(request.startDate()) || request.endDate().isAfter(LocalDate.now(ZoneOffset.UTC))
            || java.time.temporal.ChronoUnit.DAYS.between(request.startDate(),request.endDate())>3650
            || request.maxImages()<1 || request.maxImages()>25) throw bad("Invalid search dates or limit");
        requireArea(request.areaId(),a,true);
        var rows=db.query("""
          select ST_AsGeoJSON(boundary),ST_XMax(Box3D(boundary))-ST_XMin(Box3D(boundary)),
          ST_YMax(Box3D(boundary))-ST_YMin(Box3D(boundary)) from core.area_of_interest where id=?
          """,(r,n)->new Object[]{tree(r.getString(1)),r.getDouble(2),r.getDouble(3)},request.areaId());
        if(rows.isEmpty()) throw missing();
        Object[] row=rows.getFirst();
        if((double)row[1]>.5 || (double)row[2]>.5) throw bad("AOI must span at most 0.5 degrees in each direction");
        Map<String,Object> params=new LinkedHashMap<>();
        params.put("geometry",row[0]); params.put("startDate",request.startDate().toString());
        params.put("endDate",request.endDate().toString()); params.put("maxImages",request.maxImages());
        return submit(a,request.areaId(),idempotency,"LIVE",params,write(request));
    }

    @PostMapping(value="/observations",consumes=MediaType.APPLICATION_OCTET_STREAM_VALUE)
    @PreAuthorize("hasAnyRole('ANALYST','ADMIN')") @Transactional
    public ResponseEntity<Map<String,Object>> upload(@RequestHeader("Idempotency-Key") String idempotency,
            @RequestHeader("X-Sanitation-Metadata") String metadata,InputStream body,Authentication a) throws Exception {
        if(metadata.length()>5000) throw bad("Metadata exceeds limit");
        Upload input;
        try { input=json.readValue(Base64.getUrlDecoder().decode(metadata),Upload.class); }
        catch(Exception e){throw bad("Invalid observation metadata");}
        if(input.areaId()==null || input.capturedAt()==null || input.capturedAt().isAfter(Instant.now())
          || input.longitude()==null || input.latitude()==null || !Double.isFinite(input.longitude()) || !Double.isFinite(input.latitude())
          || Math.abs(input.longitude())>180 || Math.abs(input.latitude())>90 || !Boolean.TRUE.equals(input.authorizedNoPeople()))
            throw bad("Valid capture time, coordinates and authorization/privacy confirmation required");
        requireArea(input.areaId(),a,true);
        if(!Boolean.TRUE.equals(db.queryForObject("""
          select ST_Covers(boundary,ST_SetSRID(ST_MakePoint(?,?),4326)) from core.area_of_interest where id=?
          """,Boolean.class,input.longitude(),input.latitude(),input.areaId()))) throw bad("Location must be inside the AOI");
        String basis=text(input.authorizationBasis(),300,"Authorization basis");
        String attribution=text(input.attribution(),500,"Attribution");
        byte[] original=body.readNBytes(10*1024*1024+1), image=sanitize(original);
        String fingerprint=write(List.of(input,sha(original)));
        var existing=existing(a,idempotency,sha(fingerprint.getBytes(StandardCharsets.UTF_8)));
        if(existing!=null) return existing;
        var stored=store.put("sanitation-input","sanitation","observation.jpg","image/jpeg",new ByteArrayInputStream(image),10*1024*1024);
        UUID artifact=UUID.randomUUID();
        db.update("insert into core.artifact(id,storage_key,sha256,byte_size,media_type,domain,created_by) values(?,?,?,?,?,'sanitation',?)",
          artifact,stored.storageKey(),stored.sha256(),stored.byteSize(),stored.mediaType(),a.getName());
        Map<String,Object> ref=Map.of("artifact_id",artifact.toString(),"key",stored.storageKey(),"sha256",stored.sha256(),
          "media_type",stored.mediaType(),"byte_size",stored.byteSize());
        Map<String,Object> params=new LinkedHashMap<>();
        params.put("imageArtifact",ref); params.put("capturedAt",input.capturedAt().toString());
        params.put("longitude",input.longitude()); params.put("latitude",input.latitude());
        params.put("authorizationBasis",basis); params.put("attribution",attribution); params.put("authorizedNoPeople",true);
        return submit(a,input.areaId(),idempotency,"UPLOAD",params,fingerprint,artifact,stored.sha256());
    }

    private ResponseEntity<Map<String,Object>> submit(Authentication a,UUID area,String idem,String mode,Map<String,Object> params,String fingerprint) throws Exception {
        return submit(a,area,idem,mode,params,fingerprint,null,"");
    }
    private ResponseEntity<Map<String,Object>> submit(Authentication a,UUID area,String idem,String mode,Map<String,Object> params,String fingerprint,UUID artifact,String digest) throws Exception {
        if(key.length()<32) throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE,"Sanitation signing is not configured");
        String hash=sha(fingerprint.getBytes(StandardCharsets.UTF_8));
        var old=existing(a,idem,hash); if(old!=null) return old;
        UUID run=UUID.randomUUID(); params.put("runId",run.toString());
        // Use a unique internal key; the domain record owns caller-scoped idempotency.
        var job=jobs.submit("sanitation",area,"sanitation-"+run,"sanitation-v1",params,UUID.randomUUID().toString());
        String signature=sign(key,job.id().toString(),run.toString(),mode,digest);
        db.update("update core.analysis_job set input=jsonb_set(input,'{parameters,submissionSignature}',to_jsonb(?::text)) where id=?",signature,job.id());
        if(artifact!=null) db.update("insert into core.analysis_job_artifact(job_id,artifact_id) values(?,?)",job.id(),artifact);
        db.update("insert into sanitation.run(id,area_id,job_id,submitted_by,idempotency_key,request_hash,source_mode) values(?,?,?,?,?,?,?)",
          run,area,job.id(),a.getName(),idem,hash,mode);
        audit(a,"sanitation.analysis.submitted",run);
        return accepted(run,job.id(),"QUEUED");
    }
    private ResponseEntity<Map<String,Object>> existing(Authentication a,String idem,String hash) {
        if(idem==null || idem.length()<8 || idem.length()>128) throw bad("Invalid idempotency key");
        db.queryForObject("select pg_advisory_xact_lock(hashtextextended(?,0))::text",String.class,a.getName()+":"+idem);
        var rows=db.query("select r.id,r.job_id,r.request_hash,j.state from sanitation.run r join core.analysis_job j on j.id=r.job_id where r.submitted_by=? and r.idempotency_key=?",
          (r,n)->new Object[]{r.getObject(1,UUID.class),r.getObject(2,UUID.class),r.getString(3).trim(),r.getString(4)},a.getName(),idem);
        if(rows.isEmpty()) return null;
        var row=rows.getFirst(); if(!hash.equals(row[2])) throw conflict();
        return accepted((UUID)row[0],(UUID)row[1],(String)row[3]);
    }
    private ResponseEntity<Map<String,Object>> accepted(UUID run,UUID job,String state) {
        return ResponseEntity.accepted().body(Map.of("runId",run,"jobId",job,"state",state));
    }

    @GetMapping("/runs") @PreAuthorize("hasAnyRole('VIEWER','ANALYST','REVIEWER','ADMIN')")
    public List<Map<String,Object>> runs(@RequestParam UUID areaId,Authentication a) {
        requireArea(areaId,a,false);
        return db.query("select r.id,r.job_id,r.source_mode,j.state,r.created_at from sanitation.run r join core.analysis_job j on j.id=r.job_id where r.area_id=? order by r.created_at desc limit 100",
          (r,n)->Map.of("runId",r.getObject(1,UUID.class),"jobId",r.getObject(2,UUID.class),"sourceMode",r.getString(3),"state",r.getString(4),"createdAt",r.getObject(5).toString()),areaId);
    }
    @GetMapping("/runs/{id}") @PreAuthorize("hasAnyRole('VIEWER','ANALYST','REVIEWER','ADMIN')")
    public Map<String,Object> run(@PathVariable UUID id,Authentication a) {
        var rows=db.query("select area_id,job_id from sanitation.run where id=?",(r,n)->new Object[]{r.getObject(1,UUID.class),r.getObject(2,UUID.class)},id);
        if(rows.isEmpty()) throw missing(); requireArea((UUID)rows.getFirst()[0],a,false);
        return Map.of("runId",id,"jobId",rows.getFirst()[1],"observations",observations("o.run_id=?",id));
    }
    @GetMapping("/observations/{id}") @PreAuthorize("hasAnyRole('VIEWER','ANALYST','REVIEWER','ADMIN')")
    public Map<String,Object> observation(@PathVariable UUID id,Authentication a) {
        requireObservation(id,a,false); var rows=observations("o.id=?",id); if(rows.isEmpty()) throw missing(); return rows.getFirst();
    }
    private List<Map<String,Object>> observations(String condition,Object... args) {
        return db.query("""
          select o.id,o.image_id,o.source_id,o.captured_at,o.longitude,o.latitude,o.details::text,o.duplicate_alerts::text
          from sanitation.observation o where %s order by o.captured_at desc,o.id limit 100
          """.formatted(condition),(r,n)->{
            UUID id=r.getObject(1,UUID.class); Map<String,Object> out=new LinkedHashMap<>();
            out.put("id",id);out.put("imageId",r.getObject(2,UUID.class));out.put("sourceId",r.getString(3));
            out.put("capturedAt",r.getObject(4).toString());out.put("longitude",r.getDouble(5));out.put("latitude",r.getDouble(6));
            out.put("details",tree(r.getString(7)));out.put("duplicateAlerts",tree(r.getString(8)));
            out.put("reportId",db.query("""
              select a.id from sanitation.observation o join sanitation.run r on r.id=o.run_id
              join core.analysis_job_artifact ja on ja.job_id=r.job_id join core.artifact a on a.id=ja.artifact_id
              where o.id=? and a.media_type='application/json' order by a.created_at desc limit 1
              """,(rr,i)->rr.getObject(1,UUID.class),id).stream().findFirst().orElse(null));
            out.put("reviews",db.query("select version,status,candidates::text,reason,reviewer,created_at from sanitation.review where observation_id=? order by version desc",
              (rr,i)->Map.of("version",rr.getInt(1),"status",rr.getString(2),"candidates",tree(rr.getString(3)),"reason",rr.getString(4),"reviewer",rr.getString(5),"createdAt",rr.getObject(6).toString()),id));
            return out;
          },args);
    }

    @GetMapping("/observations/{id}/artifacts/{artifactId}") @PreAuthorize("hasAnyRole('VIEWER','ANALYST','REVIEWER','ADMIN')")
    public ResponseEntity<org.springframework.core.io.InputStreamResource> artifact(@PathVariable UUID id,@PathVariable UUID artifactId,Authentication a) throws Exception {
        UUID run=requireObservation(id,a,false);
        var rows=db.query("""
          select a.storage_key,a.media_type,a.byte_size,a.sha256 from core.artifact a
          join sanitation.run r on r.id=? join core.analysis_job_artifact ja on ja.job_id=r.job_id and ja.artifact_id=a.id
          where a.id=? and (a.id=(select image_id from sanitation.observation where id=?) or a.media_type='application/json')
          """,(r,n)->new Object[]{r.getString(1),r.getString(2),r.getLong(3),r.getString(4).trim()},run,artifactId,id);
        if(rows.isEmpty()) throw missing();var row=rows.getFirst();audit(a,"sanitation.evidence.inspected",id);
        return ResponseEntity.ok().contentType(MediaType.parseMediaType((String)row[1])).contentLength((Long)row[2])
          .header("X-Content-SHA256",(String)row[3]).header("Cache-Control","private, no-store")
          .body(new org.springframework.core.io.InputStreamResource(store.get((String)row[0])));
    }

    @PostMapping("/observations/{id}/reviews") @PreAuthorize("hasAnyRole('REVIEWER','ADMIN')") @Transactional
    public Map<String,Object> review(@PathVariable UUID id,@RequestBody ReviewRequest request,Authentication a) {
        requireObservation(id,a,false);
        db.queryForObject("select id from sanitation.observation where id=? for update",UUID.class,id);
        validateReview(request);
        Integer version=db.queryForObject("select coalesce(max(version),0) from sanitation.review where observation_id=?",Integer.class,id);
        if(version!=request.expectedVersion()) throw conflict();
        String reason=text(request.reason(),1000,"Review reason"); UUID review=UUID.randomUUID();
        db.update("insert into sanitation.review(id,observation_id,version,reviewer,status,candidates,reason) values(?,?,?,?,?,?::jsonb,?)",
          review,id,version+1,a.getName(),request.status(),write(request.candidates()),reason);
        audit(a,"sanitation.observation.reviewed",id);
        return Map.of("id",review,"version",version+1);
    }
    static void validateReview(ReviewRequest r) {
        if(r==null || !Set.of("CANDIDATE","NO_VISIBLE_WASTE","UNCERTAIN","UNUSABLE").contains(Objects.toString(r.status(),""))
          || r.expectedVersion()<0 || r.candidates()==null || r.candidates().size()>20
          || ("CANDIDATE".equals(r.status()) != !r.candidates().isEmpty())) throw bad("Invalid review status or candidates");
        for(Candidate c:r.candidates()) {
            if(c==null || !Set.of("WASTE_ACCUMULATION","OVERFLOWING_BIN").contains(Objects.toString(c.type(),""))
              || !Set.of("LOW","MEDIUM","HIGH","UNASSESSED").contains(Objects.toString(c.priority(),""))
              || c.box()==null || !c.box().valid() || (c.confidence()!=null && (!Double.isFinite(c.confidence()) || c.confidence()<0 || c.confidence()>1)))
                throw bad("Invalid candidate, normalized box, priority or reviewer confidence");
        }
    }
    /** Only the latest human review contributes to the prioritized findings list. */
    @GetMapping("/areas/{id}/findings") @PreAuthorize("hasAnyRole('VIEWER','ANALYST','REVIEWER','ADMIN')")
    public List<Map<String,Object>> findings(@PathVariable UUID id,Authentication a) {
        requireArea(id,a,false);
        return db.query("""
          select * from (
            select distinct on (o.id) o.id,r.id as run_id,o.captured_at,o.longitude,o.latitude,
              v.status,v.candidates::text as candidates,v.reason,v.version
            from sanitation.observation o join sanitation.run r on r.id=o.run_id
            join sanitation.review v on v.observation_id=o.id where r.area_id=?
            order by o.id,v.version desc
          ) latest where status='CANDIDATE' order by captured_at desc limit 100
          """,(r,n)->Map.of("observationId",r.getObject(1,UUID.class),"runId",r.getObject(2,UUID.class),
            "capturedAt",r.getObject(3).toString(),"longitude",r.getDouble(4),"latitude",r.getDouble(5),
            "candidates",tree(r.getString(7)),"reason",r.getString(8),"version",r.getInt(9)),id);
    }

    /** Side-by-side review only. A camera position is not a confirmed waste location. */
    @GetMapping("/comparison") @PreAuthorize("hasAnyRole('VIEWER','ANALYST','REVIEWER','ADMIN')")
    public Map<String,Object> compare(@RequestParam UUID first,@RequestParam UUID second,Authentication a) {
        if(first.equals(second)) throw bad("Choose two different observations");
        requireObservation(first,a,false);requireObservation(second,a,false);
        var rows=db.query("""
          select o.id,r.area_id,o.captured_at,o.longitude,o.latitude from sanitation.observation o
          join sanitation.run r on r.id=o.run_id where o.id in (?,?) order by o.captured_at,o.id
          """,(r,n)->new Object[]{r.getObject(1,UUID.class),r.getObject(2,UUID.class),r.getObject(3,OffsetDateTime.class),r.getDouble(4),r.getDouble(5)},first,second);
        if(rows.size()!=2 || !rows.get(0)[1].equals(rows.get(1)[1])) throw bad("Observations must share an AOI");
        Object[] x=rows.get(0),y=rows.get(1);
        double lat1=Math.toRadians((double)x[4]),lat2=Math.toRadians((double)y[4]);
        double h=Math.pow(Math.sin((lat2-lat1)/2),2)+Math.cos(lat1)*Math.cos(lat2)*Math.pow(Math.sin(Math.toRadians((double)y[3]-(double)x[3])/2),2);
        double distance=6371000*2*Math.asin(Math.min(1,Math.sqrt(h)));
        long days=java.time.Duration.between((OffsetDateTime)x[2],(OffsetDateTime)y[2]).toDays();
        String status=distance<=25 && days>=30 ? "VIEWPOINT_REVIEW_REQUIRED" : "INSUFFICIENT_SPATIAL_OR_TEMPORAL_OVERLAP";
        return Map.of("earlier",x[0],"later",y[0],"distanceMetres",distance,"daysApart",days,
          "status",status,"limitation","The 25 m and 30 day screen is exploratory. Viewpoints and visibility require review. No automatic change is inferred.");
    }
    private UUID requireObservation(UUID id,Authentication a,boolean owner) {
        var rows=db.query("select r.id,r.area_id from sanitation.observation o join sanitation.run r on r.id=o.run_id where o.id=?",
          (rs,n)->new UUID[]{rs.getObject(1,UUID.class),rs.getObject(2,UUID.class)},id);
        if(rows.isEmpty()) throw missing(); requireArea(rows.getFirst()[1],a,owner);return rows.getFirst()[0];
    }
    private void requireArea(UUID id,Authentication a,boolean owner) {
        Boolean ok=db.queryForObject("""
          select exists(select 1 from core.area_of_interest a where a.id=? and
          (a.created_by=? or ? or (? and exists(select 1 from sanitation.area_reviewer r where r.area_id=a.id and r.subject=?))))
          """,Boolean.class,id,a.getName(),admin(a),!owner,a.getName());
        if(!Boolean.TRUE.equals(ok)) throw missing();
    }
    private static boolean admin(Authentication a){return a.getAuthorities().stream().anyMatch(x->x.getAuthority().equals("ROLE_ADMIN"));}
    private void audit(Authentication a,String action,UUID id){db.update("insert into core.audit_event(id,actor_id,action,resource_type,resource_id,correlation_id) values(?,?,?,?,?,?)",UUID.randomUUID(),a.getName(),action,"sanitation",id.toString(),UUID.randomUUID().toString());}
    private String write(Object v){try{return json.writeValueAsString(v);}catch(Exception e){throw bad("Invalid JSON");}}
    private JsonNode tree(String v){try{return json.readTree(v);}catch(Exception e){throw new IllegalStateException(e);}}
    static String sign(String key,String job,String run,String mode,String digest) {
        try {var mac=javax.crypto.Mac.getInstance("HmacSHA256");mac.init(new javax.crypto.spec.SecretKeySpec(key.getBytes(StandardCharsets.UTF_8),"HmacSHA256"));
          return HexFormat.of().formatHex(mac.doFinal(String.join("\n",job,run,mode,digest).getBytes(StandardCharsets.UTF_8)));
        } catch(Exception e){throw new IllegalStateException(e);}
    }
    static String sha(byte[] data){try{return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(data));}catch(Exception e){throw new IllegalStateException(e);}}
    static byte[] sanitize(byte[] data) {
        if(data.length==0 || data.length>10*1024*1024) throw bad("Image is empty or exceeds 10 MiB");
        try(var in=ImageIO.createImageInputStream(new ByteArrayInputStream(data))) {
            var readers=ImageIO.getImageReaders(in); if(!readers.hasNext()) throw bad("JPEG or PNG required");
            ImageReader reader=readers.next();
            try {
                reader.setInput(in,true,true);
                if(!Set.of("JPEG","JPG","PNG").contains(reader.getFormatName().toUpperCase(Locale.ROOT))) throw bad("JPEG or PNG required");
                int w=reader.getWidth(0),h=reader.getHeight(0); if(w<32||h<32||(long)w*h>16_000_000) throw bad("Invalid image dimensions");
                var decoded=reader.read(0);var clean=new BufferedImage(w,h,BufferedImage.TYPE_INT_RGB);
                var g=clean.createGraphics();try{g.drawImage(decoded,0,0,null);}finally{g.dispose();}
                var out=new ByteArrayOutputStream();ImageIO.write(clean,"jpeg",out);
                if(out.size()>10*1024*1024) throw bad("Normalized image exceeds limit");return out.toByteArray();
            } finally {reader.dispose();}
        } catch(IOException e){throw bad("Corrupt image");}
    }
    private static String text(String s,int max,String field){if(s==null||s.isBlank()||s.trim().length()>max)throw bad(field+" is required");return s.trim();}
    private static ResponseStatusException bad(String s){return new ResponseStatusException(HttpStatus.BAD_REQUEST,s);}
    private static ResponseStatusException missing(){return new ResponseStatusException(HttpStatus.NOT_FOUND);}
    private static ResponseStatusException conflict(){return new ResponseStatusException(HttpStatus.CONFLICT,"Request or review changed; reload");}
    public record Grant(String subject){}
    public record Search(UUID areaId,LocalDate startDate,LocalDate endDate,int maxImages){}
    public record Upload(UUID areaId,Instant capturedAt,Double longitude,Double latitude,Boolean authorizedNoPeople,String authorizationBasis,String attribution){}
    public record Box(double x,double y,double width,double height){boolean valid(){return Double.isFinite(x)&&Double.isFinite(y)&&Double.isFinite(width)&&Double.isFinite(height)&&x>=0&&y>=0&&width>0&&height>0&&x+width<=1&&y+height<=1;}}
    public record Candidate(String type,Box box,Double confidence,String priority){}
    public record ReviewRequest(String status,List<Candidate> candidates,int expectedVersion,String reason){}
}
