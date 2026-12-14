package ai.civiclens.domains.water;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

import java.time.OffsetDateTime;
import java.util.*;

/** Projects the generic, lease-fenced processor result into Water-owned domain findings. */
@Component
public class WaterResultProjector {
    private final JdbcTemplate jdbc;
    private final ObjectMapper mapper;
    public WaterResultProjector(JdbcTemplate jdbc,ObjectMapper mapper){this.jdbc=jdbc;this.mapper=mapper;}

    @Scheduled(fixedDelayString="${civiclens.water.result-projection-ms:1500}")
    @Transactional
    public void projectCompletedResults(){
        List<UUID> jobs=jdbc.query("select r.job_id from water.analysis_request r join core.analysis_job j on j.id=r.job_id join core.analysis_execution e on e.job_id=j.id and e.attempt=j.attempt where j.state='SUCCEEDED' and e.status='SUCCEEDED' and not exists(select 1 from water.analysis_result wr where wr.job_id=j.id) order by j.updated_at limit 20",(rs,row)->rs.getObject(1,UUID.class));
        for(UUID job:jobs) project(job);
    }

    private void project(UUID jobId){
        try{
            String resultJson=jdbc.queryForObject("select (runtime_metadata->'result')::text from core.analysis_execution where job_id=? and attempt=(select attempt from core.analysis_job where id=?)",String.class,jobId,jobId);
            JsonNode result=mapper.readTree(resultJson);
            JsonNode summary=result.path("summary"), observations=result.path("observations"), comparison=result.path("comparison");
            if(!summary.isObject()||!observations.isArray()||observations.isEmpty())return;
            JsonNode latest=observations.get(observations.size()-1);
            String provider=latest.path("provider").asText("Earth Search");
            String sourceId=latest.path("scene_id").asText();
            String license=latest.path("license").asText("Copernicus Sentinel data terms");
            String attribution="Copernicus Sentinel-2 imagery via " + provider;
            List<UUID> sourceObservationIds=new ArrayList<>();
            for(JsonNode observation:observations){
                String obsProvider=observation.path("provider").asText("Earth Search");
                String obsId=observation.path("scene_id").asText();
                String obsLicense=observation.path("license").asText("Copernicus Sentinel data terms");
                String obsAttribution="Copernicus Sentinel-2 imagery via " + obsProvider;
                jdbc.update("insert into core.source_observation(id,provider,source_id,observed_at,license_id,attribution,metadata) values(?,?,?,?,?,?,?::jsonb) on conflict(provider,source_id) do nothing",
                        UUID.randomUUID(),obsProvider,obsId,OffsetDateTime.parse(observation.path("datetime").asText()),obsLicense,obsAttribution,observation.toString());
                UUID sourceObservationId=jdbc.queryForObject("select id from core.source_observation where provider=? and source_id=?",UUID.class,obsProvider,obsId);
                sourceObservationIds.add(sourceObservationId);
            }
            JsonNode request=mapper.readTree(jdbc.queryForObject("select input::text from core.analysis_job where id=?",String.class,jobId));
            JsonNode params=request.path("parameters");
            double coverage=Math.max(0,Math.min(1,summary.path("valid_coverage_percent").asDouble(0)/100.0));
            String properties=mapper.writeValueAsString(Map.of("summary",summary,"comparison",comparison.isObject()?comparison:mapper.createObjectNode(),
                    "thresholdIsExploratory",true,"dateRange",Map.of("start",params.path("startDate").asText(),"end",params.path("endDate").asText())));
            String uncertainty=mapper.writeValueAsString(Map.of("status","exploratory","independentAccuracyValidation",false,
                    "limitations",summary.path("limitations")));
            UUID finding=UUID.randomUUID();
            jdbc.update("insert into core.finding(id,job_id,domain,finding_type,status,geometry,properties,valid_coverage,uncertainty,algorithm_id,algorithm_version) values(?,?, 'water','surface_water_extent','exploratory',null,?::jsonb,? ,?::jsonb,'sentinel2-ndwi','1.0.0')",
                    finding,jobId,properties,coverage,uncertainty);
            List<Map<String,Object>> artifacts=jdbc.queryForList("select a.id,a.storage_key,a.sha256 from core.artifact a join core.analysis_job_artifact ja on ja.artifact_id=a.id where ja.job_id=?",jobId);
            // Source-only evidence is attached after the finding exists (source dates/provenance remain durable).
            for(int i=0;i<sourceObservationIds.size();i++){
                JsonNode observation=observations.get(i);
                String obsId=observation.path("scene_id").asText();
                String obsLicense=observation.path("license").asText("Copernicus Sentinel data terms");
                String obsAttribution="Copernicus Sentinel-2 imagery via "+observation.path("provider").asText("Earth Search");
                jdbc.update("insert into core.evidence_record(id,finding_id,artifact_id,source_observation_id,kind,sha256,details) values(?,?,null,?,'source-observation',null,?::jsonb)",
                        UUID.randomUUID(),finding,sourceObservationIds.get(i),mapper.writeValueAsString(Map.of("sourceId",obsId,"license",obsLicense,"attribution",obsAttribution)));
            }
            for(Map<String,Object> artifact:artifacts){
                String key=(String)artifact.get("storage_key");
                String kind=key.substring(key.lastIndexOf('/')+1);
                jdbc.update("insert into core.evidence_record(id,finding_id,artifact_id,source_observation_id,kind,sha256,details) values(?,?,?,?,?,?,?::jsonb)",
                        UUID.randomUUID(),finding,artifact.get("id"),sourceObservationIds.get(sourceObservationIds.size()-1),kind,((String)artifact.get("sha256")).trim(),
                        mapper.writeValueAsString(Map.of("sourceSceneId",sourceId,"license",license,"attribution",attribution)));
            }
            jdbc.update("insert into water.analysis_result(job_id,finding_id,observations,summary,comparison) values(?,?,?::jsonb,?::jsonb,?::jsonb)",
                    jobId,finding,observations.toString(),summary.toString(),comparison.isObject()?comparison.toString():null);
            jdbc.update("insert into core.audit_event(id,actor_id,action,resource_type,resource_id,correlation_id) select ?,created_by,'water.result.persisted','water.analysis_result',job_id::text,coalesce(correlation_id,'water-projector') from water.analysis_request r join core.analysis_job j on j.id=r.job_id where r.job_id=?",
                    UUID.randomUUID(),jobId);
        }catch(Exception ex){throw new IllegalStateException("Water result projection failed for job "+jobId,ex);}
    }
}
