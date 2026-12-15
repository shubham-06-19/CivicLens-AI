package ai.civiclens.intelligence;

import ai.civiclens.intelligence.IntelligenceTypes.*;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Repository;
import java.util.*;
import java.time.LocalDate;

@Repository
public class IntelligenceRepository {
    private final JdbcTemplate jdbc;
    private final ObjectMapper json;
    public IntelligenceRepository(JdbcTemplate jdbc, ObjectMapper json) { this.jdbc=jdbc; this.json=json; }

    public boolean canRead(UUID area, String actor, boolean admin) {
        return Boolean.TRUE.equals(jdbc.queryForObject(
            "select exists(select 1 from core.area_of_interest where id=? and (created_by=? or ?))",
            Boolean.class, area, actor, admin));
    }

    public List<Area> areas(String actor,boolean admin) {
        return jdbc.query("select id,name from core.area_of_interest where created_by=? or ? order by name,id limit 100",
            (rs,n)->new Area(rs.getObject(1,UUID.class),rs.getString(2)),actor,admin);
    }

    // All retrieval paths are constrained by the same AOI ownership predicate as the public finding API.
    public List<Finding> findings(UUID area, String actor, boolean admin, LocalDate from, LocalDate to) {
        String sql="""
            select f.id,f.job_id,f.domain,f.finding_type,f.status,f.valid_coverage,
                   f.algorithm_id,f.algorithm_version,f.properties::text,f.uncertainty::text,j.area_id,
                   f.created_at,row_number() over(partition by f.domain order by f.created_at desc,f.id) domain_rank
            from core.finding f join core.analysis_job j on j.id=f.job_id
            join core.area_of_interest a on a.id=j.area_id
            where a.id=? and (a.created_by=? or ?) and j.state='SUCCEEDED'
              and f.status in ('exploratory','validated')
              and not exists(select 1 from core.finding newer where newer.supersedes_id=f.id)
            """;
        List<Object> args=new ArrayList<>(List.of(area,actor,admin));
        if(from!=null||to!=null) {
            sql+=" and exists(select 1 from core.evidence_record e join core.source_observation s on s.id=e.source_observation_id where e.finding_id=f.id";
            if(from!=null) { sql+=" and s.observed_at >= (?::date at time zone 'UTC')"; args.add(from); }
            if(to!=null) { sql+=" and s.observed_at < ((?::date + 1) at time zone 'UTC')"; args.add(to); }
            sql+=")";
        }
        sql="select * from ("+sql+") ranked where domain_rank<=20 order by created_at desc,id";
        var rows=jdbc.query(sql,(rs,n)->new Finding(rs.getObject(1,UUID.class),rs.getObject(2,UUID.class),rs.getObject(11,UUID.class),
                rs.getString(3),rs.getString(4),rs.getString(5),rs.getDouble(6),rs.getString(7),
                rs.getString(8),read(rs.getString(9)),read(rs.getString(10)),List.of()), args.toArray());
        return rows.stream().map(f -> new Finding(f.id(),f.jobId(),f.areaId(),f.domain(),f.type(),f.status(),
            f.coverage(),f.algorithm(),f.version(),f.values(),f.uncertainty(),sources(f.id()))).toList();
    }

    private List<Source> sources(UUID finding) {
        return jdbc.query("""
            select e.id,e.source_observation_id,e.artifact_id,s.source_id,s.observed_at::text,s.license_id,s.attribution,
                   coalesce(e.sha256,a.sha256),a.media_type,a.byte_size
            from core.evidence_record e left join core.source_observation s on s.id=e.source_observation_id
            left join core.artifact a on a.id=e.artifact_id
            where e.finding_id=? order by (e.source_observation_id is null),s.observed_at desc nulls last,e.id limit 32
            """, (rs,n)->new Source(rs.getObject(1,UUID.class),rs.getObject(2,UUID.class),
                rs.getObject(3,UUID.class),rs.getString(4),rs.getString(5),rs.getString(6),rs.getString(7),
                rs.getString(8),rs.getString(9),(Long)rs.getObject(10)),finding);
    }
    private com.fasterxml.jackson.databind.JsonNode read(String value) {
        try { return json.readTree(value); } catch (Exception ex) { throw new IllegalStateException("Invalid stored JSON",ex); }
    }
    public void save(Answer answer, String actor) {
        try {
            jdbc.update("insert into intelligence.query_history(id,area_id,actor_id,question,response) values(?,?,?,?,?::jsonb)",
                answer.id(),answer.areaId(),actor,answer.question(),json.writeValueAsString(answer));
        } catch (com.fasterxml.jackson.core.JsonProcessingException ex) { throw new IllegalStateException(ex); }
        jdbc.update("insert into core.audit_event(id,actor_id,action,resource_type,resource_id,correlation_id) values(?,?,?,?,?,?)",
            UUID.randomUUID(),actor,"intelligence.query","intelligence.query",answer.id().toString(),answer.id().toString());
    }
    public Optional<Answer> answer(UUID id,String actor,boolean admin) {
        return jdbc.query("""
            select q.response::text from intelligence.query_history q join core.area_of_interest a on a.id=q.area_id
            where q.id=? and q.actor_id=? and (a.created_by=? or ?)
            """, (rs,n)-> {
                try { return json.readValue(rs.getString(1),Answer.class); }
                catch(Exception ex) { throw new IllegalStateException("Invalid stored answer",ex); }
            },id,actor,actor,admin).stream().findFirst();
    }
    public List<HistoryItem> history(UUID area,String actor,boolean admin) {
        return jdbc.query("""
            select q.id,q.question,q.created_at::text from intelligence.query_history q
            join core.area_of_interest a on a.id=q.area_id
            where q.area_id=? and q.actor_id=? and (a.created_by=? or ?)
            order by q.created_at desc limit 50
            """,(rs,n)->new HistoryItem(rs.getObject(1,UUID.class),rs.getString(2),rs.getString(3)),area,actor,actor,admin);
    }
}
