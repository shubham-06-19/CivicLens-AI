package ai.civiclens.domains.nutrition;

import ai.civiclens.processor.DomainResultPersistenceHook;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import java.util.*;

/** Runs inside the foundation's fenced result transaction. Similarity is a review signal. */
@Service
public class NutritionResultPersistence implements DomainResultPersistenceHook {
    private final JdbcTemplate jdbc;
    private final ObjectMapper json;
    public NutritionResultPersistence(JdbcTemplate jdbc,ObjectMapper json){this.jdbc=jdbc;this.json=json;}
    public boolean supports(String domain){return "nutrition".equals(domain);}
    public void persist(UUID jobId,String resultJson) {
        try {
            JsonNode result=json.readTree(resultJson);
            var target=jdbc.query("""
              select o.id,o.institution_id,a.sha256 from nutrition.observation o join core.artifact a on a.id=o.image_id
              where o.job_id=? for update of o
              """,(rs,n)->new Target(rs.getObject(1,UUID.class),rs.getObject(2,UUID.class),rs.getString(3).trim()),jobId);
            if(target.size()!=1) throw new IllegalArgumentException("Unknown Nutrition observation");
            Target t=target.getFirst();
            if(!t.id().toString().equals(result.path("observation_id").asText()) ||
               !t.sha().equals(result.path("image_sha256").asText()) ||
               !"EXPLORATORY_ONLY".equals(result.path("status").asText()))
                throw new IllegalArgumentException("Nutrition result does not match submitted evidence");
            String phash=result.path("phash").asText();
            if(!phash.matches("[0-9a-f]{16}")) throw new IllegalArgumentException("Invalid perceptual hash");
            JsonNode embedding=result.path("embedding");
            if(!embedding.isNull() && !embedding.isMissingNode()) validateVector(embedding);
            // Serialize comparisons for this institution so simultaneous results can see each other.
            jdbc.queryForObject("select id from nutrition.institution where id=? for update",UUID.class,t.institution());
            var previous=jdbc.query("""
              select id,image_sha256,phash,embedding::text from nutrition.observation
              where institution_id=? and id<>? and analysis is not null order by created_at desc limit 500
              """,(rs,n)->new Candidate(rs.getObject(1,UUID.class),rs.getString(2),rs.getString(3),rs.getString(4)),t.institution(),t.id());
            List<Map<String,Object>> alerts=new ArrayList<>();
            for(Candidate c:previous) {
                boolean exact=t.sha().equals(c.sha()==null?null:c.sha().trim());
                int distance=c.phash()==null?64:hamming(phash,c.phash().trim());
                Double cosine=null;
                if(!embedding.isNull() && !embedding.isMissingNode() && c.embedding()!=null)
                    cosine=cosine(embedding,json.readTree(c.embedding()));
                if(exact || distance<=6 || (cosine!=null && cosine>=0.95)) {
                    Map<String,Object> alert=new LinkedHashMap<>(); alert.put("observationId",c.id());alert.put("exact",exact);
                    alert.put("phashDistance",distance);alert.put("cosineSimilarity",cosine);
                    alert.put("reviewState","PENDING");alert.put("meaning","Similarity is a review signal, not proof of reuse");alerts.add(alert);
                }
            }
            Map<String,Object> safe=json.convertValue(result,Map.class); safe.remove("embedding");
            jdbc.update("""
              update nutrition.observation set analysis=?::jsonb,image_sha256=?,phash=?,embedding=?::jsonb,duplicate_alerts=?::jsonb where id=?
              """,json.writeValueAsString(safe),t.sha(),phash,embedding.isNull()||embedding.isMissingNode()?null:embedding.toString(),json.writeValueAsString(alerts),t.id());
        } catch (Exception ex) { throw new IllegalArgumentException("Unable to persist Nutrition result",ex); }
    }
    static int hamming(String a,String b){return Long.bitCount(Long.parseUnsignedLong(a,16)^Long.parseUnsignedLong(b,16));}
    static void validateVector(JsonNode a){
        if(!a.isArray()||a.size()!=384)throw new IllegalArgumentException("Invalid embedding dimensions");
        double norm=0;for(JsonNode n:a){if(!n.isNumber()||!Double.isFinite(n.asDouble()))throw new IllegalArgumentException("Invalid embedding");norm+=n.asDouble()*n.asDouble();}
        if(Math.abs(norm-1)>0.0001)throw new IllegalArgumentException("Embedding is not normalized");
    }
    static double cosine(JsonNode a,JsonNode b){validateVector(a);validateVector(b);double dot=0;for(int i=0;i<a.size();i++)dot+=a.get(i).asDouble()*b.get(i).asDouble();return Math.max(-1,Math.min(1,dot));}
    private record Target(UUID id,UUID institution,String sha){}
    private record Candidate(UUID id,String sha,String phash,String embedding){}
}
