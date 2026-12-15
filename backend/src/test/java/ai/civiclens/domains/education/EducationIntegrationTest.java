package ai.civiclens.domains.education;

import ai.civiclens.application.CivicLensApplication;
import ai.civiclens.jobs.JobService;
import ai.civiclens.processor.*;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfSystemProperty;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.request.RequestPostProcessor;
import javax.imageio.ImageIO;
import java.awt.image.BufferedImage;
import java.io.ByteArrayOutputStream;
import java.nio.charset.StandardCharsets;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@SpringBootTest(classes=CivicLensApplication.class,properties="civiclens.artifacts.root=${java.io.tmpdir}/civiclens-education-integration")
@AutoConfigureMockMvc
@EnabledIfSystemProperty(named="civiclens.db.integration",matches="true")
class EducationIntegrationTest {
    @Autowired MockMvc mvc;
    @Autowired JdbcTemplate db;
    @Autowired ObjectMapper json;
    @Autowired JobService jobs;
    @Autowired ResultPersistenceService persistence;
    @Autowired EducationProcessorResultMapper mapper;
    @Autowired ai.civiclens.artifacts.ArtifactStore store;
    @Autowired EducationQuarantineCleanup cleanup;

    static RequestPostProcessor user(String name,String role){
        return SecurityMockMvcRequestPostProcessors.jwt().jwt(j->j.subject(name)).authorities(()->"ROLE_"+role);
    }
    @Test void approvedPhotoPersistsEvidenceAndVersionedReviewWithScopedAccess() throws Exception {
        String owner="education-owner-"+UUID.randomUUID(), reviewer="education-reviewer-"+UUID.randomUUID();
        UUID area=UUID.randomUUID();
        db.update("insert into core.area_of_interest(id,name,boundary,created_by) values(?,?,ST_Multi(ST_GeomFromText('POLYGON((76 9,76.01 9,76.01 9.01,76 9.01,76 9))',4326)),?)",area,"Test area",owner);
        String facilityResponse=mvc.perform(post("/api/v1/education/facilities").with(user(owner,"ANALYST"))
          .contentType("application/json").content(json.writeValueAsString(Map.of("areaId",area,"name","Test facility","declaredConditions","Classroom with desks"))))
          .andExpect(status().isOk()).andReturn().getResponse().getContentAsString();
        UUID facility=UUID.fromString(json.readTree(facilityResponse).path("id").asText());
        mvc.perform(get("/api/v1/education/facilities")).andExpect(status().isUnauthorized());
        mvc.perform(get("/api/v1/education/facilities/"+facility+"/photos").with(user(reviewer,"REVIEWER"))).andExpect(status().isNotFound());
        mvc.perform(post("/api/v1/education/facilities/"+facility+"/reviewers").with(user(owner,"ANALYST"))
          .contentType("application/json").content(json.writeValueAsString(Map.of("subject",reviewer)))).andExpect(status().isOk());
        var bytes=new ByteArrayOutputStream();ImageIO.write(new BufferedImage(64,64,BufferedImage.TYPE_INT_RGB),"png",bytes);
        String metadata=Base64.getUrlEncoder().withoutPadding().encodeToString(json.writeValueAsBytes(Map.of(
          "category","CLASSROOM","viewpoint","north","capturedAt","2024-01-01T10:00:00Z","attribution","Test fixture",
          "license","Test only","authorizationBasis","Synthetic test fixture","facilityOnlyAuthorized",true)));
        var response=mvc.perform(post("/api/v1/education/facilities/"+facility+"/photos").with(user(owner,"ANALYST"))
          .contentType("application/octet-stream").header("X-Education-Metadata",metadata).content(bytes.toByteArray()))
          .andExpect(status().isOk()).andReturn().getResponse().getContentAsString();
        UUID photo=UUID.fromString(json.readTree(response).path("id").asText());
        mvc.perform(get("/api/v1/education/photos/"+photo+"/content").with(user(owner,"ANALYST"))).andExpect(status().isNotFound());
        mvc.perform(get("/api/v1/education/photos/"+photo+"/content").with(user(reviewer,"REVIEWER"))).andExpect(status().isOk());
        mvc.perform(post("/api/v1/education/photos/"+photo+"/inspections").with(user(owner,"ANALYST"))
          .header("Idempotency-Key","inspection-test")).andExpect(status().isConflict());
        mvc.perform(post("/api/v1/education/photos/"+photo+"/privacy-review").with(user(reviewer,"REVIEWER"))
          .contentType("application/json").content("{\"state\":\"APPROVED\",\"noPeopleConfirmed\":true}")).andExpect(status().isOk());
        var submit=post("/api/v1/education/photos/"+photo+"/inspections").with(user(owner,"ANALYST")).header("Idempotency-Key","inspection-test");
        var accepted=mvc.perform(submit).andExpect(status().isOk()).andReturn().getResponse().getContentAsString();
        UUID job=UUID.fromString(json.readTree(accepted).path("jobId").asText());
        mvc.perform(post("/api/v1/education/photos/"+photo+"/inspections").with(user(owner,"ANALYST")).header("Idempotency-Key","inspection-test"))
          .andExpect(status().isOk()).andExpect(jsonPath("$.jobId").value(job.toString()));
        var claimed=jobs.claim("education-test-worker");assertNotNull(claimed);assertEquals(job,claimed.id());
        var source=db.queryForMap("select a.storage_key,a.sha256,a.byte_size,a.media_type from core.artifact a join education.photo p on p.artifact_id=a.id where p.id=?",photo);
        var image=new ProcessorResultController.Artifact((String)source.get("storage_key"),((String)source.get("sha256")).trim(),
          ((Number)source.get("byte_size")).longValue(),(String)source.get("media_type"),"facility.jpg");
        // Synthetic processor result exercises persistence only; real model execution is recorded separately.
        var summary=new LinkedHashMap<String,Object>();summary.put("domain","education");summary.put("status","EXPLORATORY_ONLY");
        summary.put("photoId",photo.toString());summary.put("facilityId",facility.toString());summary.put("category","CLASSROOM");
        summary.put("viewpoint","north");summary.put("capturedAt","2024-01-01T10:00:00Z");summary.put("license","Test only");
        summary.put("attribution","Test fixture");summary.put("image_sha256",image.sha256());summary.put("phash","0000000000000000");
        var stored=store.put("education-test","education","report.json","application/json",
          new java.io.ByteArrayInputStream(json.writeValueAsBytes(summary)),100000);
        var report=new ProcessorResultController.Artifact(stored.storageKey(),stored.sha256(),stored.byteSize(),stored.mediaType(),"report.json");
        var result=mapper.map(claimed.executionId(),"education-test-worker",Map.of("summary",summary),List.of(image,report),json);
        persistence.persist(job,result);
        persistence.persist(job,result);
        assertEquals("SUCCEEDED",jobs.get(job).state());
        assertEquals(2,db.queryForObject("select count(*) from core.evidence_record e join core.finding f on f.id=e.finding_id where f.job_id=?",Integer.class,job));
        assertEquals(2,db.queryForObject("select count(*) from core.analysis_job_artifact where job_id=?",Integer.class,job));
        String review="{\"disposition\":\"CANDIDATE\",\"candidates\":[{\"type\":\"CRACK\",\"box\":{\"x\":0.1,\"y\":0.1,\"width\":0.2,\"height\":0.2}}],\"declaredComparison\":\"UNASSESSED\",\"reason\":\"Visible line\",\"expectedVersion\":0}";
        mvc.perform(post("/api/v1/education/inspections/"+job+"/reviews").with(user(owner,"ANALYST"))
          .contentType("application/json").content(review)).andExpect(status().isForbidden());
        mvc.perform(post("/api/v1/education/inspections/"+job+"/reviews").with(user(reviewer,"REVIEWER"))
          .contentType("application/json").content(review)).andExpect(status().isOk()).andExpect(jsonPath("$.version").value(1));
        mvc.perform(post("/api/v1/education/inspections/"+job+"/reviews").with(user(reviewer,"REVIEWER"))
          .contentType("application/json").content(review)).andExpect(status().isConflict());
        mvc.perform(get("/api/v1/education/facilities/"+facility+"/summary").with(user(owner,"ANALYST")))
          .andExpect(status().isOk()).andExpect(jsonPath("$.reviewedObservations[0].photoId").value(photo.toString()));
        mvc.perform(get("/api/v1/education/photos/"+photo+"/content").with(user("unrelated","VIEWER"))).andExpect(status().isNotFound());
        mvc.perform(get("/api/v1/education/facilities/"+facility+"/similarity?photoId="+photo).with(user(reviewer,"REVIEWER")))
          .andExpect(status().isOk());
        var rejectedResponse=mvc.perform(post("/api/v1/education/facilities/"+facility+"/photos").with(user(owner,"ANALYST"))
          .contentType("application/octet-stream").header("X-Education-Metadata",metadata).content(bytes.toByteArray()))
          .andExpect(status().isOk()).andReturn().getResponse().getContentAsString();
        UUID rejected=UUID.fromString(json.readTree(rejectedResponse).path("id").asText());
        mvc.perform(post("/api/v1/education/photos/"+rejected+"/privacy-review").with(user(reviewer,"REVIEWER"))
          .contentType("application/json").content("{\"state\":\"REJECTED\",\"noPeopleConfirmed\":false}")).andExpect(status().isOk());
        mvc.perform(get("/api/v1/education/photos/"+rejected+"/content").with(user(reviewer,"REVIEWER"))).andExpect(status().isNotFound());
        cleanup.purgeRejected();
        assertTrue(Boolean.TRUE.equals(db.queryForObject("select purged_at is not null from education.photo where id=?",Boolean.class,rejected)));
    }
}
