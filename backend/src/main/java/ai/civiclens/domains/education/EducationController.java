package ai.civiclens.domains.education;

import ai.civiclens.artifacts.ArtifactStore;
import ai.civiclens.jobs.JobService;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.core.io.InputStreamResource;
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
import java.net.URI;
import java.time.OffsetDateTime;
import java.util.*;

/** Facility-only, explicitly authorized photographs and human inspection records. */
@RestController
@RequestMapping("/api/v1/education")
public class EducationController {
    static final int MAX_BYTES=10*1024*1024;
    static final Set<String> CATEGORIES=Set.of("CLASSROOM","BUILDING","SANITATION","DRINKING_WATER","ACCESSIBILITY");
    static final Set<String> DEFECTS=Set.of("VISIBLE_DAMAGE","CRACK","LEAK_OR_DAMP","MISSING_OR_BROKEN_FIXTURE",
            "OBSTRUCTION","VISIBLE_ACCESS_BARRIER","OTHER_VISIBLE_CONDITION");
    private final JdbcTemplate db;
    private final ArtifactStore store;
    private final JobService jobs;
    private final ObjectMapper json;
    public EducationController(JdbcTemplate db,ArtifactStore store,JobService jobs,ObjectMapper json){
        this.db=db;this.store=store;this.jobs=jobs;this.json=json;
    }

    @GetMapping("/areas") @PreAuthorize("hasAnyRole('VIEWER','ANALYST','REVIEWER','ADMIN')")
    public List<Map<String,Object>> areas(Authentication auth){
        return db.query("select id,name from core.area_of_interest where created_by=? or ? order by created_at desc limit 100",
                (rs,n)->Map.of("id",rs.getObject(1,UUID.class),"name",rs.getString(2)),auth.getName(),admin(auth));
    }

    @PostMapping("/facilities") @PreAuthorize("hasAnyRole('ANALYST','ADMIN')") @Transactional
    public Map<String,Object> create(@RequestBody FacilityRequest r,Authentication auth){
        if(r==null || r.areaId()==null) throw invalid("Area required");
        String name=text(r.name(),160), declared=text(r.declaredConditions(),1000);
        if(!Boolean.TRUE.equals(db.queryForObject("select exists(select 1 from core.area_of_interest where id=? and (created_by=? or ?))",
                Boolean.class,r.areaId(),auth.getName(),admin(auth)))) throw missing();
        UUID id=UUID.randomUUID();
        db.update("insert into education.facility(id,area_id,name,declared_conditions,created_by) values(?,?,?,?,?)",
                id,r.areaId(),name,declared,auth.getName());
        audit(auth,"education.facility.created",id);
        return Map.of("id",id,"areaId",r.areaId(),"name",name,"declaredConditions",declared);
    }

    @GetMapping("/facilities") @PreAuthorize("hasAnyRole('VIEWER','ANALYST','REVIEWER','ADMIN')")
    public List<Map<String,Object>> facilities(Authentication auth){
        return db.query("""
          select f.id,f.area_id,f.name,f.declared_conditions from education.facility f
          join core.area_of_interest a on a.id=f.area_id
          where a.created_by=? or ? or exists(select 1 from education.reviewer_grant g where g.facility_id=f.id and g.subject=?)
          order by f.name limit 200
          """,(rs,n)->Map.of("id",rs.getObject(1,UUID.class),"areaId",rs.getObject(2,UUID.class),
                "name",rs.getString(3),"declaredConditions",rs.getString(4)),auth.getName(),admin(auth),auth.getName());
    }

    @PostMapping("/facilities/{id}/reviewers") @PreAuthorize("hasAnyRole('ANALYST','ADMIN')") @Transactional
    public void grant(@PathVariable UUID id,@RequestBody Grant r,Authentication auth){
        facility(id,auth,true);
        if(r==null) throw invalid("Reviewer required");
        db.update("insert into education.reviewer_grant(facility_id,subject) values(?,?) on conflict do nothing",id,text(r.subject(),200));
        audit(auth,"education.reviewer.granted",id);
    }
    @DeleteMapping("/facilities/{id}/reviewers/{subject}") @PreAuthorize("hasAnyRole('ANALYST','ADMIN')") @Transactional
    public void revoke(@PathVariable UUID id,@PathVariable String subject,Authentication auth){
        facility(id,auth,true);
        db.update("delete from education.reviewer_grant where facility_id=? and subject=?",id,subject);
        audit(auth,"education.reviewer.revoked",id);
    }

    /** Raw JPEG/PNG with bounded base64url JSON metadata; no original EXIF is retained. */
    @PostMapping(value="/facilities/{id}/photos",consumes="application/octet-stream")
    @PreAuthorize("hasAnyRole('ANALYST','ADMIN')") @Transactional
    public Map<String,Object> upload(@PathVariable UUID id,@RequestHeader("X-Education-Metadata") String metadata,
                                     InputStream body,Authentication auth)throws Exception {
        facility(id,auth,true);
        if(metadata.length()>6000) throw invalid("Metadata too large");
        PhotoRequest r;
        try {r=json.readValue(Base64.getUrlDecoder().decode(metadata),PhotoRequest.class);}
        catch(Exception e){throw invalid("Invalid photograph metadata");}
        if(r==null || !Boolean.TRUE.equals(r.facilityOnlyAuthorized()) || !CATEGORIES.contains(Objects.toString(r.category(),""))
                || r.capturedAt()==null || r.capturedAt().isAfter(OffsetDateTime.now())
                || r.viewpoint()==null || !r.viewpoint().matches("[a-zA-Z0-9_-]{1,80}"))
            throw invalid("Facility-only authorization, category, viewpoint and past capture date required");
        String basis=text(r.authorizationBasis(),300), attribution=text(r.attribution(),500), license=text(r.license(),200);
        String url=sourceUrl(r.sourceUrl());
        byte[] clean=sanitize(body.readNBytes(MAX_BYTES+1));
        var stored=store.put("education-input","education","facility.jpg","image/jpeg",new ByteArrayInputStream(clean),MAX_BYTES);
        UUID artifact=UUID.randomUUID(), photo=UUID.randomUUID();
        db.update("insert into core.artifact(id,storage_key,sha256,byte_size,media_type,domain,created_by) values(?,?,?,?,?,'education',?)",
                artifact,stored.storageKey(),stored.sha256(),stored.byteSize(),stored.mediaType(),auth.getName());
        db.update("""
          insert into education.photo(id,facility_id,artifact_id,category,viewpoint,captured_at,source_url,attribution,license,authorization_basis,submitted_by)
          values(?,?,?,?,?,?,?,?,?,?,?)
          """,photo,id,artifact,r.category(),r.viewpoint(),r.capturedAt(),url,attribution,license,basis,auth.getName());
        audit(auth,"education.photo.submitted",photo);
        return Map.of("id",photo,"privacyState","PENDING","sha256",stored.sha256());
    }

    @GetMapping("/facilities/{id}/photos") @PreAuthorize("hasAnyRole('VIEWER','ANALYST','REVIEWER','ADMIN')")
    public List<Map<String,Object>> photos(@PathVariable UUID id,Authentication auth){
        facility(id,auth,false);
        return db.query("""
          select p.id,p.category,p.viewpoint,p.captured_at,p.source_url,p.attribution,p.license,p.privacy_state,a.sha256
          from education.photo p join core.artifact a on a.id=p.artifact_id where p.facility_id=? order by p.captured_at desc limit 200
          """,(rs,n)->{
            Map<String,Object> m=new LinkedHashMap<>();m.put("id",rs.getObject(1,UUID.class));m.put("category",rs.getString(2));
            m.put("viewpoint",rs.getString(3));m.put("capturedAt",rs.getObject(4,OffsetDateTime.class).toString());
            m.put("sourceUrl",rs.getString(5));m.put("attribution",rs.getString(6));m.put("license",rs.getString(7));
            m.put("privacyState",rs.getString(8));m.put("sha256",rs.getString(9).trim());return m;
          },id);
    }

    @GetMapping("/photos/{id}/content") @PreAuthorize("hasAnyRole('VIEWER','ANALYST','REVIEWER','ADMIN')")
    public ResponseEntity<InputStreamResource> content(@PathVariable UUID id,Authentication auth)throws Exception{
        Photo p=photo(id,auth,false);
        if("REJECTED".equals(p.privacy()) || (!"APPROVED".equals(p.privacy()) && !reviewer(auth))) throw missing();
        audit(auth,"education.photo.inspected",id);
        return ResponseEntity.ok().contentType(MediaType.IMAGE_JPEG).contentLength(p.size())
            .header("Cache-Control","private, no-store").header("X-Content-SHA256",p.sha())
            .header("X-Content-Type-Options","nosniff").body(new InputStreamResource(store.get(p.key())));
    }

    @PostMapping("/photos/{id}/privacy-review") @PreAuthorize("hasAnyRole('REVIEWER','ADMIN')") @Transactional
    public void privacy(@PathVariable UUID id,@RequestBody PrivacyReview r,Authentication auth){
        Photo p=photo(id,auth,true);
        if(p.submitter().equals(auth.getName())) throw invalid("A different reviewer must inspect the photograph");
        if(r==null || !Set.of("APPROVED","REJECTED").contains(Objects.toString(r.state(),""))
                || ("APPROVED".equals(r.state()) && !Boolean.TRUE.equals(r.noPeopleConfirmed())))
            throw invalid("Confirm no people are visible before approval");
        if(!"PENDING".equals(p.privacy())) throw new ResponseStatusException(HttpStatus.CONFLICT,"Privacy review already recorded");
        db.update("update education.photo set privacy_state=?,privacy_reviewer=?,privacy_reviewed_at=now() where id=?",
                r.state(),auth.getName(),id);
        audit(auth,"education.photo.privacy_"+r.state().toLowerCase(Locale.ROOT),id);
    }

    @PostMapping("/photos/{id}/inspections") @PreAuthorize("hasAnyRole('ANALYST','REVIEWER','ADMIN')") @Transactional
    public Map<String,Object> inspect(@PathVariable UUID id,@RequestHeader("Idempotency-Key") String key,Authentication auth){
        if(key==null || !key.matches("[A-Za-z0-9_-]{8,80}")) throw invalid("Invalid idempotency key");
        Photo p=photo(id,auth,true);
        if(!"APPROVED".equals(p.privacy())) throw new ResponseStatusException(HttpStatus.CONFLICT,"Privacy approval required");
        var prior=db.query("select job_id from education.inspection where photo_id=? and request_key=?",
            (rs,n)->rs.getObject(1,UUID.class),id,key);
        if(!prior.isEmpty()) return Map.of("jobId",prior.getFirst());
        UUID area=facility(p.facility(),auth,false);
        Map<String,Object> ref=Map.of("artifact_id",p.artifact().toString(),"key",p.key(),"sha256",p.sha(),
                "media_type","image/jpeg","byte_size",p.size());
        Map<String,Object> params=new LinkedHashMap<>();
        params.put("facilityOnlyApproved",true);params.put("facilityId",p.facility().toString());params.put("photoId",id.toString());
        params.put("category",p.category());params.put("viewpoint",p.viewpoint());params.put("capturedAt",p.captured());
        params.put("attribution",p.attribution());params.put("license",p.license());params.put("sourceUrl",p.url());
        params.put("imageArtifact",ref);
        var job=jobs.submit("education",area,"education-"+id+"-"+key,"education-v1",params,UUID.randomUUID().toString());
        db.update("insert into education.inspection(job_id,photo_id,submitted_by,request_key) values(?,?,?,?)",
                job.id(),id,auth.getName(),key);
        audit(auth,"education.inspection.submitted",job.id());
        return Map.of("jobId",job.id(),"state",job.state());
    }

    @GetMapping("/facilities/{id}/inspections") @PreAuthorize("hasAnyRole('VIEWER','ANALYST','REVIEWER','ADMIN')")
    public List<Map<String,Object>> inspections(@PathVariable UUID id,Authentication auth){
        facility(id,auth,false);
        return db.query("""
          select i.job_id,i.photo_id,j.state,i.result::text,p.category,p.viewpoint,p.captured_at
          from education.inspection i join education.photo p on p.id=i.photo_id
          join core.analysis_job j on j.id=i.job_id where p.facility_id=?
          order by i.created_at desc limit 200
          """,(rs,n)->{
            UUID job=rs.getObject(1,UUID.class);
            Map<String,Object> m=new LinkedHashMap<>();m.put("jobId",job);m.put("photoId",rs.getObject(2,UUID.class));
            m.put("state",rs.getString(3));m.put("result",tree(rs.getString(4)));m.put("category",rs.getString(5));
            m.put("viewpoint",rs.getString(6));m.put("capturedAt",rs.getObject(7,OffsetDateTime.class).toString());
            m.put("reviews",db.query("""
              select version,reviewer,disposition,candidates::text,declared_comparison,reason,created_at
              from education.review where job_id=? order by version desc
              """,(rr,i)->Map.of("version",rr.getInt(1),"reviewer",rr.getString(2),"disposition",rr.getString(3),
                "candidates",tree(rr.getString(4)),"declaredComparison",rr.getString(5),"reason",rr.getString(6),
                "createdAt",rr.getObject(7,OffsetDateTime.class).toString()),job));
            return m;
          },id);
    }

    @GetMapping("/facilities/{id}/summary") @PreAuthorize("hasAnyRole('VIEWER','ANALYST','REVIEWER','ADMIN')")
    public Map<String,Object> summary(@PathVariable UUID id,Authentication auth){
        facility(id,auth,false);
        var reviewed=db.query("""
          select distinct on (p.id) p.id,p.category,p.captured_at,i.job_id,r.version,r.disposition,
            r.candidates::text,r.declared_comparison,r.reason from education.photo p
          join education.inspection i on i.photo_id=p.id join education.review r on r.job_id=i.job_id
          where p.facility_id=? and p.privacy_state='APPROVED'
          order by p.id,r.created_at desc,r.version desc
          """,(rs,n)->Map.of("photoId",rs.getObject(1,UUID.class),"category",rs.getString(2),
            "capturedAt",rs.getObject(3,OffsetDateTime.class).toString(),"jobId",rs.getObject(4,UUID.class),
            "version",rs.getInt(5),"disposition",rs.getString(6),"candidates",tree(rs.getString(7)),
            "declaredComparison",rs.getString(8),"reason",rs.getString(9)),id);
        return Map.of("reviewedObservations",reviewed,"status","HUMAN_REVIEW_ONLY",
            "limitations","Visible observations at capture time only; no structural safety or compliance assessment.");
    }

    @GetMapping("/facilities/{id}/comparison-candidates") @PreAuthorize("hasAnyRole('VIEWER','ANALYST','REVIEWER','ADMIN')")
    public List<Map<String,Object>> comparisonCandidates(@PathVariable UUID id,Authentication auth){
        facility(id,auth,false);
        return db.query("""
          select a.id,b.id,a.category,a.viewpoint,a.captured_at,b.captured_at
          from education.photo a join education.photo b on a.facility_id=b.facility_id
            and a.category=b.category and a.viewpoint=b.viewpoint and a.captured_at<b.captured_at
          where a.facility_id=? and a.privacy_state='APPROVED' and b.privacy_state='APPROVED'
          order by b.captured_at desc limit 100
          """,(rs,n)->Map.of("earlierPhotoId",rs.getObject(1,UUID.class),"laterPhotoId",rs.getObject(2,UUID.class),
            "category",rs.getString(3),"viewpoint",rs.getString(4),
            "earlierAt",rs.getObject(5,OffsetDateTime.class).toString(),"laterAt",rs.getObject(6,OffsetDateTime.class).toString(),
            "status","VIEWPOINT_REVIEW_REQUIRED"),id);
    }

    @PostMapping("/inspections/{id}/reviews") @PreAuthorize("hasAnyRole('REVIEWER','ADMIN')") @Transactional
    public Map<String,Object> review(@PathVariable UUID id,@RequestBody ReviewRequest r,Authentication auth){
        validateReview(r);
        var rows=db.query("""
          select p.facility_id,i.result is not null from education.inspection i
          join education.photo p on p.id=i.photo_id where i.job_id=? for update of i
          """,(rs,n)->new Object[]{rs.getObject(1,UUID.class),rs.getBoolean(2)},id);
        if(rows.isEmpty()) throw missing();
        facility((UUID)rows.getFirst()[0],auth,false);
        if(!(Boolean)rows.getFirst()[1]) throw new ResponseStatusException(HttpStatus.CONFLICT,"Inspection not complete");
        Integer current=db.queryForObject("select coalesce(max(version),0) from education.review where job_id=?",Integer.class,id);
        if(current==null || current!=r.expectedVersion()) throw new ResponseStatusException(HttpStatus.CONFLICT,"Review changed; reload");
        try {
            db.update("insert into education.review(job_id,version,reviewer,disposition,candidates,declared_comparison,reason) values(?,?,?,?,?::jsonb,?,?)",
                id,current+1,auth.getName(),r.disposition(),json.writeValueAsString(r.candidates()),r.declaredComparison(),text(r.reason(),1000));
        }catch(com.fasterxml.jackson.core.JsonProcessingException e){throw invalid("Invalid candidates");}
        audit(auth,"education.inspection.reviewed",id);
        return Map.of("version",current+1);
    }

    /** Ranked similarity is a review aid, never evidence of a defect or a matching viewpoint. */
    @GetMapping("/facilities/{id}/similarity") @PreAuthorize("hasAnyRole('VIEWER','ANALYST','REVIEWER','ADMIN')")
    public List<Map<String,Object>> similarity(@PathVariable UUID id,@RequestParam UUID photoId,Authentication auth){
        facility(id,auth,false);
        var rows=db.query("""
          select distinct on (p.id) p.id,a.sha256,i.result->>'phash',i.embedding::text
          from education.photo p join core.artifact a on a.id=p.artifact_id
          join education.inspection i on i.photo_id=p.id where p.facility_id=? and p.privacy_state='APPROVED'
          and i.result is not null order by p.id,i.created_at desc limit 200
          """,(rs,n)->new Similar(rs.getObject(1,UUID.class),rs.getString(2).trim(),rs.getString(3),tree(rs.getString(4))),id);
        var target=rows.stream().filter(x->x.id().equals(photoId)).findFirst().orElseThrow(EducationController::missing);
        List<Map<String,Object>> matches=new ArrayList<>();
        for(var x:rows) if(!x.id().equals(photoId)){
            Map<String,Object> m=new LinkedHashMap<>();m.put("photoId",x.id());m.put("exact",x.sha().equals(target.sha()));
            m.put("phashDistance",Long.bitCount(Long.parseUnsignedLong(x.hash(),16)^Long.parseUnsignedLong(target.hash(),16)));
            m.put("cosine",cosine(x.vector(),target.vector()));matches.add(m);
        }
        matches.sort(Comparator.<Map<String,Object>>comparingDouble(m->m.get("cosine") instanceof Number v?-v.doubleValue():Double.POSITIVE_INFINITY)
            .thenComparingInt(m->(Integer)m.get("phashDistance")));
        return matches.stream().limit(3).toList();
    }

    private UUID facility(UUID id,Authentication auth,boolean owner){
        var rows=db.query("""
          select f.area_id,a.created_by from education.facility f join core.area_of_interest a on a.id=f.area_id
          where f.id=? and (a.created_by=? or ? or (?=false and exists(
            select 1 from education.reviewer_grant g where g.facility_id=f.id and g.subject=?)))
          """,(rs,n)->rs.getObject(1,UUID.class),id,auth.getName(),admin(auth),owner,auth.getName());
        if(rows.isEmpty()) throw missing();return rows.getFirst();
    }
    private Photo photo(UUID id,Authentication auth,boolean lock){
        var rows=db.query("""
          select p.facility_id,p.artifact_id,a.storage_key,a.sha256,a.byte_size,p.category,p.viewpoint,
            p.captured_at,p.attribution,p.license,p.source_url,p.privacy_state,p.submitted_by
          from education.photo p join core.artifact a on a.id=p.artifact_id where p.id=?
          """+(lock?" for update of p":""),(rs,n)->new Photo(rs.getObject(1,UUID.class),rs.getObject(2,UUID.class),
          rs.getString(3),rs.getString(4).trim(),rs.getLong(5),rs.getString(6),rs.getString(7),
          rs.getObject(8,OffsetDateTime.class).toString(),rs.getString(9),rs.getString(10),rs.getString(11),rs.getString(12),rs.getString(13)),id);
        if(rows.isEmpty()) throw missing();Photo p=rows.getFirst();facility(p.facility(),auth,false);return p;
    }
    static byte[] sanitize(byte[] bytes)throws IOException{
        if(bytes.length==0 || bytes.length>MAX_BYTES) throw invalid("Photograph exceeds size bounds");
        try(var in=ImageIO.createImageInputStream(new ByteArrayInputStream(bytes))){
            if(in==null) throw invalid("Unsupported image");
            var readers=ImageIO.getImageReaders(in);
            if(!readers.hasNext()) throw invalid("Unsupported image");
            ImageReader reader=readers.next();
            try{
                reader.setInput(in,true,true);
                String format=reader.getFormatName().toLowerCase(Locale.ROOT);
                int w=reader.getWidth(0),h=reader.getHeight(0);
                if(!Set.of("jpeg","jpg","png").contains(format) || Math.min(w,h)<32 || (long)w*h>16_000_000)
                    throw invalid("Unsupported image dimensions or format");
                var image=reader.read(0);
                var clean=new BufferedImage(w,h,BufferedImage.TYPE_INT_RGB);
                var g=clean.createGraphics();g.setColor(java.awt.Color.WHITE);g.fillRect(0,0,w,h);g.drawImage(image,0,0,null);g.dispose();
                var out=new ByteArrayOutputStream();if(!ImageIO.write(clean,"jpeg",out) || out.size()>MAX_BYTES) throw invalid("Image encoding failed");
                return out.toByteArray();
            }finally{reader.dispose();}
        }catch(IOException e){throw invalid("Corrupt image");}
    }
    static void validateReview(ReviewRequest r){
        if(r==null || r.expectedVersion()<0 || r.candidates()==null || r.candidates().size()>20
          || !Set.of("CANDIDATE","NO_VISIBLE_DEFECT","UNCERTAIN").contains(Objects.toString(r.disposition(),""))
          || !Set.of("AGREES","DISCREPANCY","UNASSESSED").contains(Objects.toString(r.declaredComparison(),""))
          || ("CANDIDATE".equals(r.disposition()) != !r.candidates().isEmpty())) throw invalid("Invalid review");
        text(r.reason(),1000);
        for(var c:r.candidates()) if(c==null || !DEFECTS.contains(Objects.toString(c.type(),"")) || c.box()==null || !c.box().valid())
            throw invalid("Invalid visible candidate or normalized box");
    }
    static String sourceUrl(String s){
        if(s==null || s.isBlank()) return null;
        try{URI u=URI.create(s);if(s.length()>1000 || !"https".equalsIgnoreCase(u.getScheme()) || u.getHost()==null
                || u.getUserInfo()!=null || u.getQuery()!=null || u.getFragment()!=null)throw invalid("Invalid source URL");return s;}
        catch(IllegalArgumentException e){throw invalid("Invalid source URL");}
    }
    private static String text(String s,int max){if(s==null || s.isBlank() || s.length()>max)throw invalid("Invalid text field");return s.trim();}
    private static ResponseStatusException invalid(String s){return new ResponseStatusException(HttpStatus.BAD_REQUEST,s);}
    private static ResponseStatusException missing(){return new ResponseStatusException(HttpStatus.NOT_FOUND);}
    private static boolean admin(Authentication a){return a.getAuthorities().stream().anyMatch(x->x.getAuthority().equals("ROLE_ADMIN"));}
    private static boolean reviewer(Authentication a){return admin(a)||a.getAuthorities().stream().anyMatch(x->x.getAuthority().equals("ROLE_REVIEWER"));}
    private void audit(Authentication a,String action,UUID id){db.update("insert into core.audit_event(id,actor_id,action,resource_type,resource_id,correlation_id) values(?,?,?,?,?,?)",
            UUID.randomUUID(),a.getName(),action,"education",id.toString(),UUID.randomUUID().toString());}
    private JsonNode tree(String s){try{return s==null?null:json.readTree(s);}catch(Exception e){throw new IllegalStateException("Invalid stored Education JSON",e);}}
    static Double cosine(JsonNode a,JsonNode b){
        if(a==null || b==null || !a.isArray() || !b.isArray() || a.size()!=384 || b.size()!=384)return null;
        double dot=0,aa=0,bb=0;for(int i=0;i<384;i++){double x=a.get(i).asDouble(),y=b.get(i).asDouble();dot+=x*y;aa+=x*x;bb+=y*y;}
        return aa>0 && bb>0 && Double.isFinite(dot)?dot/Math.sqrt(aa*bb):null;
    }
    record Photo(UUID facility,UUID artifact,String key,String sha,long size,String category,String viewpoint,String captured,
                 String attribution,String license,String url,String privacy,String submitter){}
    record Similar(UUID id,String sha,String hash,JsonNode vector){}
    public record FacilityRequest(UUID areaId,String name,String declaredConditions){}
    public record Grant(String subject){}
    public record PhotoRequest(String category,String viewpoint,OffsetDateTime capturedAt,String sourceUrl,String attribution,
                               String license,String authorizationBasis,Boolean facilityOnlyAuthorized){}
    public record PrivacyReview(String state,Boolean noPeopleConfirmed){}
    public record ReviewRequest(String disposition,List<Candidate> candidates,String declaredComparison,String reason,int expectedVersion){}
    public record Candidate(String type,Box box){}
    public record Box(double x,double y,double width,double height){
        boolean valid(){return Double.isFinite(x)&&Double.isFinite(y)&&Double.isFinite(width)&&Double.isFinite(height)
          &&x>=0&&y>=0&&width>0&&height>0&&x+width<=1&&y+height<=1;}
    }
}
