package ai.civiclens.domains.development;

import ai.civiclens.processor.DomainResultPersistenceHook;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import java.util.UUID;

@Service
public class DevelopmentResultPersistence implements DomainResultPersistenceHook {
    private final JdbcTemplate jdbc; private final ObjectMapper json;
    public DevelopmentResultPersistence(JdbcTemplate jdbc,ObjectMapper json){this.jdbc=jdbc;this.json=json;}
    public boolean supports(String domain){return "development".equals(domain);}
    @Transactional public void persist(UUID job,String value){
        try {
            var tree=json.readTree(value);
            if(!"EXPLORATORY_ONLY".equals(tree.path("status").asText())||tree.path("scenes").size()!=2)
                throw new IllegalArgumentException("Invalid Development summary");
            UUID finding=jdbc.queryForObject("select id from core.finding where job_id=? and domain='development' and finding_type='exploratory_spectral_change'",UUID.class,job);
            var prior=jdbc.query("select summary::text from development.analysis_result where job_id=?",(r,n)->r.getString(1),job);
            if(!prior.isEmpty()){
                if(!json.readTree(prior.getFirst()).equals(tree))throw new IllegalStateException("Conflicting Development result");
                return;
            }
            jdbc.update("insert into development.analysis_result(job_id,finding_id,summary) values(?,?,?::jsonb)",job,finding,value);
        } catch(Exception ex){throw new IllegalStateException("Development result persistence failed",ex);}
    }
}
