package ai.civiclens.domains.roads;

import ai.civiclens.processor.DomainResultPersistenceHook;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import java.util.UUID;

@Service
public class RoadsResultPersistence implements DomainResultPersistenceHook {
    private final JdbcTemplate jdbc;
    private final ObjectMapper mapper;
    public RoadsResultPersistence(JdbcTemplate jdbc, ObjectMapper mapper) { this.jdbc=jdbc; this.mapper=mapper; }
    public boolean supports(String domain) { return "roads".equals(domain); }
    @Transactional
    public void persist(UUID jobId, String json) {
        try {
            var result = mapper.readTree(json);
            if (!"roads".equals(result.path("domain").asText()) || !result.path("observations").isArray())
                throw new IllegalArgumentException("Invalid Roads summary");
            var existing = jdbc.query("select summary::text from roads.analysis_result where job_id=?", (rs,n)->rs.getString(1), jobId);
            if (!existing.isEmpty()) {
                if (!mapper.readTree(existing.getFirst()).equals(result)) throw new IllegalStateException("Conflicting Roads result");
                return;
            }
            jdbc.update("insert into roads.analysis_result(job_id,summary) values(?,?::jsonb)",jobId,json);
        } catch (Exception error) { throw new IllegalArgumentException("Unable to persist Roads result",error); }
    }
}
