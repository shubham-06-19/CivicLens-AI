package ai.civiclens.domains.nutrition;

import ai.civiclens.artifacts.ArtifactStore;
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

import javax.imageio.ImageIO;
import javax.imageio.ImageReader;
import javax.imageio.stream.ImageInputStream;
import java.awt.image.BufferedImage;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.time.LocalDate;
import java.util.*;

/** Authorized, food-only observation records. Original automated results remain immutable. */
@RestController
@RequestMapping("/api/v1/nutrition")
public class NutritionController {
    static final int MAX_BYTES = 10 * 1024 * 1024;
    private final JdbcTemplate jdbc;
    private final JobService jobs;
    private final ArtifactStore store;
    private final ObjectMapper json;
    private final String submissionKey;

    public NutritionController(JdbcTemplate jdbc, JobService jobs, ArtifactStore store, ObjectMapper json,
            @org.springframework.beans.factory.annotation.Value("${NUTRITION_SUBMISSION_KEY:}") String submissionKey) {
        this.jdbc=jdbc; this.jobs=jobs; this.store=store; this.json=json; this.submissionKey=submissionKey;
    }

    @PostMapping("/institutions") @PreAuthorize("hasAnyRole('ANALYST','ADMIN')") @Transactional
    public Map<String,Object> institution(@RequestBody InstitutionRequest request, Authentication auth) {
        if (request == null || request.areaId()==null) throw invalid("Area is required");
        String name=text(request.name(),160,"Institution name");
        if (!Boolean.TRUE.equals(jdbc.queryForObject("select exists(select 1 from core.area_of_interest where id=? and (created_by=? or ?))",Boolean.class,request.areaId(),auth.getName(),admin(auth)))) throw missing();
        UUID id=UUID.randomUUID();
        jdbc.update("insert into nutrition.institution(id,area_id,name,created_by) values(?,?,?,?)",id,request.areaId(),name,auth.getName());
        audit(auth,"nutrition.institution.created",id);
        return Map.of("id",id,"areaId",request.areaId(),"name",name);
    }

    @GetMapping("/institutions") @PreAuthorize("hasAnyRole('VIEWER','ANALYST','REVIEWER','ADMIN')")
    public List<Map<String,Object>> institutions(Authentication auth) {
        return jdbc.query("""
          select i.id,i.area_id,i.name from nutrition.institution i
          where i.created_by=? or ? or exists(select 1 from nutrition.reviewer_grant g where g.institution_id=i.id and g.subject=?)
          order by i.name
          """,(rs,n)->Map.of("id",rs.getObject(1,UUID.class),"areaId",rs.getObject(2,UUID.class),"name",rs.getString(3)),auth.getName(),admin(auth),auth.getName());
    }

    @PostMapping("/institutions/{id}/reviewers") @PreAuthorize("hasAnyRole('ANALYST','ADMIN')") @Transactional
    public void grant(@PathVariable UUID id,@RequestBody GrantRequest request,Authentication auth) {
        requireOwner(id,auth);
        String subject=text(request.subject(),200,"Reviewer subject");
        jdbc.update("insert into nutrition.reviewer_grant(institution_id,subject) values(?,?) on conflict do nothing",id,subject);
        audit(auth,"nutrition.reviewer.granted",id);
    }

    /** Raw JPEG/PNG body; base64url UTF-8 JSON metadata is supplied separately in the bounded header. */
    @PostMapping(value="/observations",consumes="application/octet-stream")
    @PreAuthorize("hasAnyRole('ANALYST','ADMIN')") @Transactional
    public ResponseEntity<Map<String,Object>> submit(@RequestHeader("Idempotency-Key") String key,
            @RequestHeader("X-Nutrition-Metadata") String metadata, InputStream body, Authentication auth) throws Exception {
        if (submissionKey==null || submissionKey.length()<32) throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE,"Nutrition submission signing is not configured");
        if (key.length()<8 || key.length()>128 || metadata.length()>6000) throw invalid("Invalid submission headers");
        Submission input;
        try { input=json.readValue(Base64.getUrlDecoder().decode(metadata),Submission.class); }
        catch (Exception ex) { throw invalid("Invalid observation metadata"); }
        if (input.institutionId()==null || input.serviceDate()==null || input.serviceDate().isAfter(LocalDate.now())) throw invalid("Valid institution and past or current service date required");
        if (!Boolean.TRUE.equals(input.foodOnlyConfirmed())) throw invalid("Food-only and authorization confirmation required");
        String basis=text(input.authorizationBasis(),300,"Authorization basis");
        String attribution=text(input.attribution(),500,"Attribution");
        List<String> menu=items(input.declaredMenu());
        if(menu.isEmpty()) throw invalid("Declared menu must contain at least one item");
        UUID area=requireOwner(input.institutionId(),auth);
        byte[] original=body.readNBytes(MAX_BYTES+1);
        byte[] image=sanitizeImage(original);
        String hash=sha(json.writeValueAsBytes(List.of(input.institutionId(),input.serviceDate(),menu,basis,attribution,sha(original))));
        // Serialize requests for the same caller and key, including concurrent submissions.
        jdbc.queryForObject("select pg_advisory_xact_lock(hashtextextended(?,0))::text",String.class,auth.getName()+":"+key);
        var existing=jdbc.query("select id,job_id,request_hash from nutrition.observation where submitted_by=? and idempotency_key=?",
                (rs,n)->new Existing(rs.getObject(1,UUID.class),rs.getObject(2,UUID.class),rs.getString(3).trim()),auth.getName(),key);
        if (!existing.isEmpty()) {
            if (!existing.getFirst().hash().equals(hash)) throw new ResponseStatusException(HttpStatus.CONFLICT,"Idempotency key was used for different content");
            return accepted(existing.getFirst().id(),existing.getFirst().job());
        }
        jdbc.queryForObject("select id from nutrition.institution where id=? for update",UUID.class,input.institutionId());
        String menuJson=json.writeValueAsString(menu);
        var latest=jdbc.query("select id,version,items::text from nutrition.menu_version where institution_id=? and service_date=? order by version desc limit 1",
                (rs,n)->new Menu(rs.getObject(1,UUID.class),rs.getInt(2),rs.getString(3)),input.institutionId(),input.serviceDate());
        UUID menuId; int version;
        if (!latest.isEmpty() && json.readTree(latest.getFirst().items()).equals(json.valueToTree(menu))) {
            menuId=latest.getFirst().id(); version=latest.getFirst().version();
        } else {
            menuId=UUID.randomUUID(); version=latest.isEmpty()?1:latest.getFirst().version()+1;
            jdbc.update("insert into nutrition.menu_version(id,institution_id,service_date,version,items,created_by) values(?,?,?,?,?::jsonb,?)",menuId,input.institutionId(),input.serviceDate(),version,menuJson,auth.getName());
        }
        UUID observation=UUID.randomUUID(), artifact=UUID.randomUUID();
        var stored=store.put("nutrition-input","nutrition","meal.jpg","image/jpeg",new ByteArrayInputStream(image),MAX_BYTES);
        jdbc.update("insert into core.artifact(id,storage_key,sha256,byte_size,media_type,domain,created_by) values(?,?,?,?,?,'nutrition',?)",
                artifact,stored.storageKey(),stored.sha256(),stored.byteSize(),stored.mediaType(),auth.getName());
        Map<String,Object> ref=Map.of("artifact_id",artifact.toString(),"key",stored.storageKey(),"sha256",stored.sha256(),"media_type",stored.mediaType(),"byte_size",stored.byteSize());
        Map<String,Object> params=new LinkedHashMap<>();
        params.put("observationId",observation.toString()); params.put("serviceDate",input.serviceDate().toString());
        params.put("declaredMenu",menu); params.put("menuVersion",version); params.put("foodOnlyConfirmed",true);
        params.put("authorizationBasis",basis); params.put("attribution",attribution); params.put("imageArtifact",ref);
        var job=jobs.submit("nutrition",area,"nutrition-"+UUID.randomUUID(),"nutrition-v1",params,UUID.randomUUID().toString());
        String signature=sign(submissionKey,job.id().toString(),observation.toString(),stored.storageKey(),stored.sha256(),stored.byteSize());
        jdbc.update("update core.analysis_job set input=jsonb_set(input,'{parameters,submissionSignature}',to_jsonb(?::text)) where id=?",signature,job.id());
        jdbc.update("insert into core.analysis_job_artifact(job_id,artifact_id) values(?,?)",job.id(),artifact);
        jdbc.update("""
          insert into nutrition.observation(id,institution_id,menu_id,job_id,image_id,request_hash,idempotency_key,submitted_by,authorization_basis,attribution)
          values(?,?,?,?,?,?,?,?,?,?)
          """,observation,input.institutionId(),menuId,job.id(),artifact,hash,key,auth.getName(),basis,attribution);
        audit(auth,"nutrition.observation.submitted",observation);
        return accepted(observation,job.id());
    }

    @GetMapping("/observations") @PreAuthorize("hasAnyRole('VIEWER','ANALYST','REVIEWER','ADMIN')")
    public List<Map<String,Object>> history(@RequestParam UUID institutionId,Authentication auth) {
        requireAccess(institutionId,auth);
        return observations("o.institution_id=?",institutionId);
    }

    @GetMapping("/observations/{id}") @PreAuthorize("hasAnyRole('VIEWER','ANALYST','REVIEWER','ADMIN')")
    public Map<String,Object> observation(@PathVariable UUID id,Authentication auth) {
        var institutions=jdbc.query("select institution_id from nutrition.observation where id=?",(rs,n)->rs.getObject(1,UUID.class),id);
        if(institutions.isEmpty()) throw missing();
        requireAccess(institutions.getFirst(),auth);
        var rows=observations("o.id=?",id);
        if(rows.isEmpty()) throw missing();
        return rows.getFirst();
    }

    private List<Map<String,Object>> observations(String condition,Object... arguments) {
        String sql="""
          select o.id,o.job_id,j.state,m.service_date,m.version,m.items::text,o.analysis::text,o.duplicate_alerts::text,
                 o.image_id,o.attribution,o.authorization_basis from nutrition.observation o
          join nutrition.menu_version m on m.id=o.menu_id join core.analysis_job j on j.id=o.job_id
          where %s order by m.service_date desc,o.created_at desc limit 100
          """.formatted(condition);
        return jdbc.query(sql,(rs,n)->{
            Map<String,Object> item=new LinkedHashMap<>();
            item.put("id",rs.getObject(1,UUID.class));item.put("jobId",rs.getObject(2,UUID.class));item.put("state",rs.getString(3));
            item.put("serviceDate",rs.getObject(4,LocalDate.class));item.put("menuVersion",rs.getInt(5));item.put("declaredMenu",tree(rs.getString(6)));
            item.put("analysis",tree(rs.getString(7)));item.put("duplicateAlerts",tree(rs.getString(8)));item.put("imageId",rs.getObject(9,UUID.class));
            item.put("attribution",rs.getString(10));item.put("authorizationBasis",rs.getString(11));
            UUID id=(UUID)item.get("id");
            item.put("artifacts",jdbc.query("select a.id,a.media_type,a.storage_key from core.artifact a join core.analysis_job_artifact ja on ja.artifact_id=a.id where ja.job_id=? order by a.storage_key",
                    (rr,i)->Map.of("id",rr.getObject(1,UUID.class),"mediaType",rr.getString(2),"name",rr.getString(3).substring(rr.getString(3).lastIndexOf('/')+1)),item.get("jobId")));
            item.put("reviews",jdbc.query("select reviewer,disposition,visible_items::text,comparison::text,reason,created_at from nutrition.review where observation_id=? order by created_at desc",
                    (rr,i)->Map.of("reviewer",rr.getString(1),"disposition",rr.getString(2),"visibleItems",tree(rr.getString(3)),"comparison",tree(rr.getString(4)),"reason",rr.getString(5),"createdAt",rr.getObject(6).toString()),id));
            return item;
          },arguments);
    }

    @GetMapping("/observations/{id}/similar") @PreAuthorize("hasAnyRole('VIEWER','ANALYST','REVIEWER','ADMIN')")
    public List<Map<String,Object>> similar(@PathVariable UUID id,Authentication auth) {
        var targets=jdbc.query("select institution_id,embedding::text,phash from nutrition.observation where id=? and analysis is not null",
            (rs,n)->new Object[]{rs.getObject(1,UUID.class),rs.getString(2),rs.getString(3)},id);
        if(targets.isEmpty()) throw missing();
        Object[] target=targets.getFirst(); requireAccess((UUID)target[0],auth);
        JsonNode vector=tree((String)target[1]); String hash=((String)target[2]).trim();
        var candidates=jdbc.query("select id,embedding::text,phash from nutrition.observation where institution_id=? and id<>? and analysis is not null order by created_at desc limit 500",
            (rs,n)->new Object[]{rs.getObject(1,UUID.class),rs.getString(2),rs.getString(3)},target[0],id);
        List<Map<String,Object>> results=new ArrayList<>();
        for(Object[] candidate:candidates) {
            Map<String,Object> match=new LinkedHashMap<>(); match.put("observationId",candidate[0]);
            match.put("phashDistance",candidate[2]==null?null:NutritionResultPersistence.hamming(hash,((String)candidate[2]).trim()));
            match.put("cosineSimilarity",vector.isNull()||candidate[1]==null?null:NutritionResultPersistence.cosine(vector,tree((String)candidate[1])));
            results.add(match);
        }
        results.sort(Comparator.<Map<String,Object>>comparingDouble(m->m.get("cosineSimilarity") instanceof Number n?-n.doubleValue():Double.POSITIVE_INFINITY)
            .thenComparingInt(m->m.get("phashDistance") instanceof Number n?n.intValue():64));
        return results.stream().limit(3).toList();
    }

    @GetMapping("/observations/{id}/artifacts/{artifactId}") @PreAuthorize("hasAnyRole('VIEWER','ANALYST','REVIEWER','ADMIN')")
    public ResponseEntity<org.springframework.core.io.InputStreamResource> artifact(@PathVariable UUID id,@PathVariable UUID artifactId,Authentication auth) throws Exception {
        var institutions=jdbc.query("select institution_id from nutrition.observation where id=?",(rs,n)->rs.getObject(1,UUID.class),id);
        if(institutions.isEmpty()) throw missing();
        requireAccess(institutions.getFirst(),auth);
        var rows=jdbc.query("""
          select a.storage_key,a.media_type,a.byte_size,a.sha256 from nutrition.observation o
          join core.analysis_job_artifact ja on ja.job_id=o.job_id join core.artifact a on a.id=ja.artifact_id
          where o.id=? and a.id=?
          """,(rs,n)->new Object[]{rs.getString(1),rs.getString(2),rs.getLong(3),rs.getString(4).trim()},id,artifactId);
        if(rows.isEmpty()) throw missing();
        Object[] row=rows.getFirst();
        var stream=store.get((String)row[0]); audit(auth,"nutrition.evidence.inspected",id);
        return ResponseEntity.ok().contentType(org.springframework.http.MediaType.parseMediaType((String)row[1]))
          .contentLength((Long)row[2]).header("X-Content-SHA256",(String)row[3]).header("Cache-Control","private, no-store")
          .body(new org.springframework.core.io.InputStreamResource(stream));
    }

    @PostMapping("/observations/{id}/reviews") @PreAuthorize("hasAnyRole('REVIEWER','ADMIN')") @Transactional
    public Map<String,Object> review(@PathVariable UUID id,@RequestBody ReviewRequest request,Authentication auth) {
        var rows=jdbc.query("""
          select o.institution_id,m.items::text,j.state from nutrition.observation o join nutrition.menu_version m on m.id=o.menu_id
          join core.analysis_job j on j.id=o.job_id where o.id=? for update of o
          """,(rs,n)->new ReviewTarget(rs.getObject(1,UUID.class),rs.getString(2),rs.getString(3)),id);
        if (rows.isEmpty()) throw missing();
        var target=rows.getFirst(); requireAccess(target.institution(),auth);
        if (!"SUCCEEDED".equals(target.state())) throw new ResponseStatusException(HttpStatus.CONFLICT,"Analysis must finish before review");
        if (request==null || !Set.of("CONFIRM","CORRECT","DEFER").contains(Objects.toString(request.disposition(),""))) throw invalid("Invalid review disposition");
        List<String> visible=items(request.visibleItems());
        if (!"DEFER".equals(request.disposition()) && visible.isEmpty()) throw invalid("Record visible items or defer the review");
        String reason=text(request.reason(),1000,"Review reason");
        List<String> declared=new ArrayList<>(); tree(target.menu()).forEach(n->declared.add(n.asText()));
        Map<String,Object> comparison=compare(declared,visible,"DEFER".equals(request.disposition()));
        UUID review=UUID.randomUUID();
        try {
            jdbc.update("insert into nutrition.review(id,observation_id,reviewer,disposition,visible_items,comparison,reason) values(?,?,?,?,?::jsonb,?::jsonb,?)",
                    review,id,auth.getName(),request.disposition(),json.writeValueAsString(visible),json.writeValueAsString(comparison),reason);
        } catch (Exception ex) { throw new IllegalStateException("Could not save review",ex); }
        audit(auth,"nutrition.observation.reviewed",id);
        return Map.of("id",review,"comparison",comparison);
    }

    static Map<String,Object> compare(List<String> declared,List<String> visible,boolean deferred) {
        Set<String> seen=new HashSet<>(); visible.forEach(v->seen.add(v.toLowerCase(Locale.ROOT)));
        List<String> matched=deferred?List.of():declared.stream().filter(v->seen.contains(v.toLowerCase(Locale.ROOT))).toList();
        List<String> unobserved=deferred?List.of():declared.stream().filter(v->!seen.contains(v.toLowerCase(Locale.ROOT))).toList();
        return Map.of("matched",matched,"notObserved",unobserved,"status",deferred?"DEFERRED":"HUMAN_REVIEWED","limitations","Not observed does not establish absence or consumption.");
    }

    static String sign(String key,String job,String observation,String storageKey,String sha,long size) {
        try {
            var mac=javax.crypto.Mac.getInstance("HmacSHA256");
            mac.init(new javax.crypto.spec.SecretKeySpec(key.getBytes(StandardCharsets.UTF_8),"HmacSHA256"));
            return HexFormat.of().formatHex(mac.doFinal(String.join("\n",job,observation,storageKey,sha,Long.toString(size)).getBytes(StandardCharsets.UTF_8)));
        } catch (Exception ex) { throw new IllegalStateException("Unable to sign Nutrition submission",ex); }
    }

    static byte[] sanitizeImage(byte[] bytes) {
        if (bytes.length==0 || bytes.length>MAX_BYTES) throw invalid("Image exceeds the 10 MiB limit or is empty");
        try (ImageInputStream in=ImageIO.createImageInputStream(new ByteArrayInputStream(bytes))) {
            Iterator<ImageReader> readers=ImageIO.getImageReaders(in);
            if (!readers.hasNext()) throw invalid("Image must be JPEG or PNG");
            ImageReader reader=readers.next();
            try {
                reader.setInput(in,true,true);
                if (!Set.of("JPEG","JPG","PNG").contains(reader.getFormatName().toUpperCase(Locale.ROOT))) throw invalid("Image must be JPEG or PNG");
                int w=reader.getWidth(0),h=reader.getHeight(0);
                if (w<32 || h<32 || (long)w*h>16_000_000) throw invalid("Image dimensions are outside allowed bounds");
                BufferedImage decoded=reader.read(0), clean=new BufferedImage(w,h,BufferedImage.TYPE_INT_RGB);
                var graphics=clean.createGraphics(); try { graphics.drawImage(decoded,0,0,null); } finally { graphics.dispose(); }
                ByteArrayOutputStream out=new ByteArrayOutputStream(); ImageIO.write(clean,"jpeg",out);
                if (out.size()>MAX_BYTES) throw invalid("Normalized image exceeds size limit");
                return out.toByteArray();
            } finally { reader.dispose(); }
        } catch (IOException ex) { throw invalid("Image is corrupt"); }
    }

    static List<String> items(List<String> raw) {
        if (raw==null || raw.size()>50) throw invalid("Item list is required and limited to 50");
        var result=new ArrayList<String>(); var seen=new HashSet<String>();
        for (String v:raw) { String item=text(v,100,"Food item"); if (!seen.add(item.toLowerCase(Locale.ROOT))) throw invalid("Duplicate food item"); result.add(item); }
        return List.copyOf(result);
    }
    private UUID requireOwner(UUID id,Authentication auth) {
        var areas=jdbc.query("select area_id from nutrition.institution where id=? and (created_by=? or ?)",(rs,n)->rs.getObject(1,UUID.class),id,auth.getName(),admin(auth));
        if (areas.isEmpty()) throw missing(); return areas.getFirst();
    }
    private void requireAccess(UUID id,Authentication auth) {
        if (!Boolean.TRUE.equals(jdbc.queryForObject("select exists(select 1 from nutrition.institution i where i.id=? and (i.created_by=? or ? or exists(select 1 from nutrition.reviewer_grant g where g.institution_id=i.id and g.subject=?)))",Boolean.class,id,auth.getName(),admin(auth),auth.getName()))) throw missing();
    }
    private static boolean admin(Authentication auth) { return auth.getAuthorities().stream().anyMatch(a->a.getAuthority().equals("ROLE_ADMIN")); }
    private JsonNode tree(String value) { try { return value==null?json.nullNode():json.readTree(value); } catch (Exception ex) { throw new IllegalStateException(ex); } }
    private void audit(Authentication auth,String action,UUID id) { jdbc.update("insert into core.audit_event(id,actor_id,action,resource_type,resource_id,correlation_id) values(?,?,?,?,?,?)",UUID.randomUUID(),auth.getName(),action,"nutrition",id.toString(),UUID.randomUUID().toString()); }
    private static String text(String value,int max,String field) { if (value==null || value.isBlank() || value.trim().length()>max) throw invalid(field+" is required and must be within the limit"); return value.trim(); }
    private static String sha(byte[] data) { try { return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(data)); } catch (Exception ex) { throw new IllegalStateException(ex); } }
    private static ResponseStatusException invalid(String message) { return new ResponseStatusException(HttpStatus.BAD_REQUEST,message); }
    private static ResponseStatusException missing() { return new ResponseStatusException(HttpStatus.NOT_FOUND); }
    private static ResponseEntity<Map<String,Object>> accepted(UUID id,UUID job) { return ResponseEntity.accepted().body(Map.of("id",id,"jobId",job,"state","QUEUED")); }
    public record InstitutionRequest(UUID areaId,String name) {}
    public record GrantRequest(String subject) {}
    public record Submission(UUID institutionId,LocalDate serviceDate,List<String> declaredMenu,Boolean foodOnlyConfirmed,String authorizationBasis,String attribution) {}
    public record ReviewRequest(String disposition,List<String> visibleItems,String reason) {}
    private record Existing(UUID id,UUID job,String hash) {}
    private record Menu(UUID id,int version,String items) {}
    private record ReviewTarget(UUID institution,String menu,String state) {}
}
