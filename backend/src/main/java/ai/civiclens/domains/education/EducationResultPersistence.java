package ai.civiclens.domains.education;

import ai.civiclens.processor.DomainResultPersistenceHook;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import java.util.UUID;

@Service
public class EducationResultPersistence implements DomainResultPersistenceHook {
    private final JdbcTemplate jdbc;
    private final ObjectMapper json;
    public EducationResultPersistence(JdbcTemplate jdbc,ObjectMapper json){this.jdbc=jdbc;this.json=json;}
    public boolean supports(String domain){return "education".equals(domain);}

    public void persist(UUID jobId,String resultJson) {
        try {
            var result=json.readTree(resultJson);
            var rows=jdbc.query("""
                select p.id,p.facility_id,p.category,p.viewpoint,a.sha256,p.privacy_state
                from education.inspection i join education.photo p on p.id=i.photo_id
                join core.artifact a on a.id=p.artifact_id where i.job_id=? for update of i
                """,(rs,n)->new String[]{rs.getObject(1).toString(),rs.getObject(2).toString(),rs.getString(3),
                    rs.getString(4),rs.getString(5).trim(),rs.getString(6)},jobId);
            if(rows.size()!=1) throw new IllegalArgumentException("Unknown Education inspection");
            var t=rows.getFirst();
            if(!"education".equals(result.path("domain").asText()) || !"APPROVED".equals(t[5])
                    || !t[0].equals(result.path("photoId").asText()) || !t[1].equals(result.path("facilityId").asText())
                    || !t[2].equals(result.path("category").asText()) || !t[3].equals(result.path("viewpoint").asText())
                    || !t[4].equals(result.path("image_sha256").asText())
                    || !result.path("phash").asText().matches("[0-9a-f]{16}"))
                throw new IllegalArgumentException("Education result does not match approved source");
            var vector=result.path("embedding");
            if(!vector.isNull() && !vector.isMissingNode()) {
                if(!vector.isArray() || vector.size()!=384) throw new IllegalArgumentException("Invalid embedding");
                double norm=0;
                for(var v:vector){if(!v.isNumber() || !Double.isFinite(v.asDouble())) throw new IllegalArgumentException("Invalid embedding"); norm+=v.asDouble()*v.asDouble();}
                if(Math.abs(norm-1)>0.0001) throw new IllegalArgumentException("Invalid embedding norm");
            }
            var safe=result.deepCopy();
            if(safe instanceof com.fasterxml.jackson.databind.node.ObjectNode obj) obj.remove("embedding");
            jdbc.update("update education.inspection set result=?::jsonb,embedding=?::jsonb where job_id=?",json.writeValueAsString(safe),
                    vector.isNull() || vector.isMissingNode()?null:vector.toString(),jobId);
        } catch(Exception ex){throw new IllegalArgumentException("Unable to persist Education result",ex);}
    }
}
