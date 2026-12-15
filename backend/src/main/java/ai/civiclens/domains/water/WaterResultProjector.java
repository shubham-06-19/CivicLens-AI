package ai.civiclens.domains.water;

import ai.civiclens.processor.DomainResultPersistenceHook;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

import java.util.UUID;

/** Water-owned result projection invoked within core's fenced result transaction. */
@Component
public class WaterResultProjector implements DomainResultPersistenceHook {
    private final JdbcTemplate jdbc;
    private final ObjectMapper mapper;
    public WaterResultProjector(JdbcTemplate jdbc,ObjectMapper mapper){this.jdbc=jdbc;this.mapper=mapper;}
    @Override public boolean supports(String domain){return "water".equals(domain);}

    @Override
    @Transactional
    public void persist(UUID jobId,String resultJson){
        try {
            JsonNode result=mapper.readTree(resultJson);
            JsonNode summary=result.path("summary"),observations=result.path("observations"),comparison=result.path("comparison");
            if(!summary.isObject()||!observations.isArray()||observations.isEmpty())
                throw new IllegalArgumentException("Water processor result lacks its summary or source observations");
            UUID finding=jdbc.queryForObject("select id from core.finding where job_id=? and domain='water' and finding_type='surface_water_extent' order by created_at desc limit 1",UUID.class,jobId);
            jdbc.update("insert into water.analysis_result(job_id,finding_id,observations,summary,comparison) values(?,?,?::jsonb,?::jsonb,?::jsonb)",
                    jobId,finding,observations.toString(),summary.toString(),comparison.isObject()?comparison.toString():null);
            jdbc.update("insert into core.audit_event(id,actor_id,action,resource_type,resource_id,correlation_id) select ?,created_by,'water.result.persisted','water.analysis_result',job_id::text,coalesce(correlation_id,'water-result') from water.analysis_request r join core.analysis_job j on j.id=r.job_id where r.job_id=?",UUID.randomUUID(),jobId);
        } catch(Exception ex) { throw new IllegalStateException("Water result projection failed for job "+jobId,ex); }
    }
}
