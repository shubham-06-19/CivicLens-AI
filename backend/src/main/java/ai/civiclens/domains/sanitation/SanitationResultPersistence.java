package ai.civiclens.domains.sanitation;

import ai.civiclens.processor.DomainResultPersistenceHook;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import java.util.*;

/** Runs in the core fenced result transaction. Duplicate signals remain unconfirmed. */
@Service
public class SanitationResultPersistence implements DomainResultPersistenceHook {
    private final JdbcTemplate db; private final ObjectMapper json;
    public SanitationResultPersistence(JdbcTemplate db,ObjectMapper json){this.db=db;this.json=json;}
    public boolean supports(String domain){return "sanitation".equals(domain);}
    public void persist(UUID job,String value) {
        try {
            JsonNode result=json.readTree(value);
            var rows=db.query("select id,area_id from sanitation.run where job_id=? for update",
              (r,n)->new UUID[]{r.getObject(1,UUID.class),r.getObject(2,UUID.class)},job);
            if(rows.size()!=1 || !"sanitation".equals(result.path("domain").asText())
               || !"EXPLORATORY_ONLY".equals(result.path("status").asText())
               || !rows.getFirst()[0].toString().equals(result.path("run_id").asText())
               || !result.path("observations").isArray()) throw new IllegalArgumentException("Invalid sanitation result");
            UUID run=rows.getFirst()[0],area=rows.getFirst()[1];
            db.queryForObject("select id from core.area_of_interest where id=? for update",UUID.class,area);
            for(JsonNode o:result.path("observations")) {
                String sha=o.path("sha256").asText(),phash=o.path("phash").asText(),source=o.path("source_id").asText();
                if(!sha.matches("[a-f0-9]{64}")||!phash.matches("[a-f0-9]{16}")||source.isBlank()||source.length()>200)
                    throw new IllegalArgumentException("Invalid image provenance");
                JsonNode embedding=o.path("embedding"); if(!embedding.isMissingNode()&&!embedding.isNull()) validateVector(embedding);
                UUID image=db.queryForObject("select id from core.artifact where storage_key=? and sha256=?",
                  UUID.class,o.path("image_key").asText(),sha);
                var prior=db.query("""
                  select o.id,o.sha256,o.phash,o.embedding::text from sanitation.observation o
                  join sanitation.run r on r.id=o.run_id where r.area_id=? order by o.captured_at desc limit 500
                  """,(r,n)->new Object[]{r.getObject(1,UUID.class),r.getString(2).trim(),r.getString(3).trim(),r.getString(4)},area);
                List<Map<String,Object>> alerts=new ArrayList<>();
                for(var p:prior) {
                    boolean exact=sha.equals(p[1]); int distance=Long.bitCount(Long.parseUnsignedLong(phash,16)^Long.parseUnsignedLong((String)p[2],16));
                    Double cosine=embedding.isMissingNode()||embedding.isNull()||p[3]==null?null:cosine(embedding,json.readTree((String)p[3]));
                    if(exact||distance<=6||(cosine!=null&&cosine>=.95)) {
                        Map<String,Object> alert=new LinkedHashMap<>();alert.put("observationId",p[0]);alert.put("exact",exact);
                        alert.put("phashDistance",distance);alert.put("cosineSimilarity",cosine);alerts.add(alert);
                    }
                }
                var safe=(com.fasterxml.jackson.databind.node.ObjectNode)o.deepCopy(); safe.remove("embedding");
                db.update("""
                  insert into sanitation.observation(id,run_id,image_id,source_id,captured_at,longitude,latitude,sha256,phash,embedding,details,duplicate_alerts)
                  values(?,?,?,?,?::timestamptz,?,?,?,?,?::jsonb,?::jsonb,?::jsonb)
                  """,UUID.randomUUID(),run,image,source,o.path("captured_at").asText(),o.path("longitude").asDouble(),o.path("latitude").asDouble(),
                  sha,phash,embedding.isMissingNode()||embedding.isNull()?null:embedding.toString(),safe.toString(),json.writeValueAsString(alerts));
            }
        } catch(Exception e){throw new IllegalArgumentException("Unable to persist sanitation result",e);}
    }
    static void validateVector(JsonNode v) {
        if(!v.isArray()||v.size()!=384)throw new IllegalArgumentException("Invalid embedding dimensions");
        double norm=0;for(var n:v){if(!n.isNumber()||!Double.isFinite(n.asDouble()))throw new IllegalArgumentException("Invalid embedding");norm+=n.asDouble()*n.asDouble();}
        if(Math.abs(norm-1)>1e-4)throw new IllegalArgumentException("Invalid embedding norm");
    }
    static double cosine(JsonNode a,JsonNode b){validateVector(a);validateVector(b);double v=0;for(int i=0;i<a.size();i++)v+=a.get(i).asDouble()*b.get(i).asDouble();return Math.max(-1,Math.min(1,v));}
}
