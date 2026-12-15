package ai.civiclens.domains.development;

import ai.civiclens.application.CivicLensApplication;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfSystemProperty;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.test.context.support.WithMockUser;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.security.authentication.TestingAuthenticationToken;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;
import java.time.LocalDate;
import java.util.UUID;
import static org.junit.jupiter.api.Assertions.*;

@SpringBootTest(classes=CivicLensApplication.class,webEnvironment=SpringBootTest.WebEnvironment.MOCK)
@EnabledIfSystemProperty(named="civiclens.db.integration",matches="true")
class DevelopmentPostgisTest {
    @Autowired JdbcTemplate db;
    @Autowired DevelopmentController controller;
    @Autowired DevelopmentResultPersistence persistence;
    @Autowired ai.civiclens.jobs.JobService jobs;
    @Autowired com.fasterxml.jackson.databind.ObjectMapper json;

    @Test @Transactional @WithMockUser(username="owner",roles={"ANALYST","REVIEWER"})
    void projectsSitesResultsAndReviewAreScopedAndPersisted(@org.junit.jupiter.api.io.TempDir java.nio.file.Path temp) throws Exception {
        var auth=SecurityContextHolder.getContext().getAuthentication();
        UUID area=UUID.randomUUID();
        db.update("""
            insert into core.area_of_interest(id,name,boundary,created_by)
            values(?,?,ST_Multi(ST_GeomFromText('POLYGON((72.89 19.11,72.93 19.11,72.93 19.14,72.89 19.14,72.89 19.11))',4326)),?)
            """,area,"Test area","owner");
        var project=controller.createProject(new DevelopmentController.ProjectRequest(area,"Project"),auth);
        var site=controller.createSite(project.id(),new DevelopmentController.SiteRequest("Site",72.91,19.125),auth);
        assertThrows(IllegalArgumentException.class,()->controller.createSite(project.id(),
            new DevelopmentController.SiteRequest("Outside",73d,19.125),auth));
        var other=new TestingAuthenticationToken("other","unused","ROLE_ANALYST");
        assertThrows(ResponseStatusException.class,()->controller.sites(project.id(),other));
        var milestone=controller.addMilestone(project.id(),new DevelopmentController.MilestoneRequest("Foundation",LocalDate.of(2025,3,18),"Declared"),auth);
        assertEquals(2,controller.addMilestone(project.id(),new DevelopmentController.MilestoneRequest("Foundation",LocalDate.of(2025,3,19),"Revised"),auth).version());
        var response=controller.submit(new DevelopmentController.AnalysisRequest(project.id(),site.id(),
            LocalDate.of(2025,3,12),LocalDate.of(2025,3,22),.1,20d,milestone.id()),"development-test-"+UUID.randomUUID(),auth);
        UUID job=(UUID)response.getBody().get("jobId");
        UUID finding=UUID.randomUUID();
        db.update("""
            insert into core.finding(id,job_id,domain,finding_type,status,properties,valid_coverage,uncertainty,algorithm_id,algorithm_version)
            values(?,?,'development','exploratory_spectral_change','exploratory','{}',0.5,'{}','test','1')
            """,finding,job);
        String summary="{\"status\":\"EXPLORATORY_ONLY\",\"scenes\":[{\"id\":\"a\"},{\"id\":\"b\"}]}";
        persistence.persist(job,summary);persistence.persist(job,summary);
        assertNotNull(controller.detail(job,auth).get("summary"));
        assertEquals("WITHIN_INTERVAL",((java.util.Map<?,?>)controller.detail(job,auth).get("milestone")).get("timing"));
        assertThrows(ResponseStatusException.class,()->controller.detail(job,other));
        var photoController=new DevelopmentController(db,jobs,json,new ai.civiclens.artifacts.LocalArtifactStore(temp.toString()));
        var bytes=new java.io.ByteArrayOutputStream();
        javax.imageio.ImageIO.write(new java.awt.image.BufferedImage(48,48,java.awt.image.BufferedImage.TYPE_INT_RGB),"png",bytes);
        assertThrows(ResponseStatusException.class,()->photoController.photo(job,true,"Owner",new java.io.ByteArrayInputStream(bytes.toByteArray()),other));
        UUID photo=(UUID)photoController.photo(job,true,"Owner",new java.io.ByteArrayInputStream(bytes.toByteArray()),auth).get("artifactId");
        assertEquals(1,((java.util.List<?>)controller.detail(job,auth).get("photos")).size());
        assertEquals(1,controller.review(job,new DevelopmentController.ReviewRequest("UNCERTAIN","Review needed",photo,0),auth).get("version"));
        assertThrows(ResponseStatusException.class,()->controller.review(job,
            new DevelopmentController.ReviewRequest("UNCERTAIN","Stale",null,0),auth));
    }
}
