package ai.civiclens;

import ai.civiclens.application.CivicLensApplication;
import ai.civiclens.artifacts.ArtifactStore;
import ai.civiclens.jobs.JobService;
import ai.civiclens.processor.ProcessorResultController;
import ai.civiclens.processor.ResultPersistenceService;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.condition.EnabledIfSystemProperty;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors;
import org.springframework.test.web.servlet.MockMvc;

import java.io.ByteArrayInputStream;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Map;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;

@SpringBootTest(classes = CivicLensApplication.class, webEnvironment = SpringBootTest.WebEnvironment.MOCK,
        properties = "civiclens.artifacts.root=${java.io.tmpdir}/civiclens-r3-test-artifacts")
@AutoConfigureMockMvc
@EnabledIfSystemProperty(named = "civiclens.db.integration", matches = "true")
class BackendResultPersistenceIntegrationTest {
    private static final String POLYGON = "{\"type\":\"Polygon\",\"coordinates\":[[[76,9],[76.01,9],[76.01,9.01],[76,9.01],[76,9]]]}";
    @Autowired JdbcTemplate jdbc;
    @Autowired JobService jobs;
    @Autowired ResultPersistenceService results;
    @Autowired ArtifactStore store;
    @Autowired MockMvc mvc;

    @BeforeEach void cleanDatabase() {
        jdbc.execute("TRUNCATE core.processor_result,core.analysis_job_artifact,core.evidence_record,core.finding,core.analysis_execution,core.artifact,core.source_observation,core.audit_event,core.analysis_job,core.area_of_interest CASCADE");
    }

    @Test void processorResultPersistsArtifactEvidenceFindingAndFinalStateExactlyOnce() throws Exception {
        UUID area = area("result-owner");
        var submitted = job(area, "result-key-" + UUID.randomUUID());
        var claimed = jobs.claim("worker-r3");
        assertEquals(submitted.id(), claimed.id());
        byte[] bytes = "real test artifact bytes".getBytes(StandardCharsets.UTF_8);
        var stored = store.put("job-" + submitted.id(), "water", "summary.json", "application/json", new ByteArrayInputStream(bytes), 4096);
        var finding = new ProcessorResultController.Finding("surface_water_extent", "exploratory", POLYGON,
                "{\"areaSqm\":12}", 0.95, "{\"method\":\"exploratory\"}", "water-ndwi", "1.0",
                List.of(new ProcessorResultController.Evidence(stored.storageKey(), null, null, null, null, null,
                        "derived-raster", stored.sha256(), "{}"),
                        new ProcessorResultController.Evidence(null, "test-provider", "observation-" + UUID.randomUUID(),
                                "2025-03-12T00:00:00Z", "test-license", "Test attribution", "source-observation", null, "{}")));
        var artifact = new ProcessorResultController.Artifact(stored.storageKey(), stored.sha256(), stored.byteSize(), stored.mediaType(), "summary.json");
        var result = new ProcessorResultController.Result(claimed.executionId(), "worker-r3", "{\"summary\":{},\"observations\":[{\"scene_id\":\"test\"}],\"runtimeMs\":7}", List.of(artifact), List.of(finding));

        results.persist(submitted.id(), result);
        results.persist(submitted.id(), result);

        assertEquals("SUCCEEDED", jobs.get(submitted.id()).state());
        assertEquals(1, jdbc.queryForObject("select count(*) from core.analysis_job_artifact where job_id=?", Integer.class, submitted.id()));
        assertEquals(1, jdbc.queryForObject("select count(*) from core.finding where job_id=?", Integer.class, submitted.id()));
        assertEquals(2, jdbc.queryForObject("select count(*) from core.evidence_record e join core.finding f on f.id=e.finding_id where f.job_id=?", Integer.class, submitted.id()));
        assertEquals(1, jdbc.queryForObject("select count(*) from core.source_observation",Integer.class));
        assertEquals(1, jdbc.queryForObject("select count(*) from core.processor_result where execution_id=?", Integer.class, claimed.executionId()));
        UUID findingId=jdbc.queryForObject("select id from core.finding where job_id=?",UUID.class,submitted.id());
        mvc.perform(get("/api/v1/water/analysis-requests/{id}",submitted.id()).with(SecurityMockMvcRequestPostProcessors.jwt().jwt(jwt->jwt.subject("result-owner")).authorities(()->"ROLE_VIEWER")))
                .andExpect(status().isOk()).andExpect(jsonPath("$.artifacts[0].name").value("summary.json"));
        mvc.perform(get("/api/v1/findings/{id}",findingId).with(SecurityMockMvcRequestPostProcessors.jwt().jwt(jwt->jwt.subject("result-owner")).authorities(()->"ROLE_VIEWER")))
                .andExpect(status().isOk()).andExpect(jsonPath("$.provenance.length()").value(2))
                .andExpect(jsonPath("$.values.areaSqm").value(12))
                .andExpect(jsonPath("$.uncertainty.method").value("exploratory"))
                .andExpect(jsonPath("$.provenance[0].details").isMap());
        mvc.perform(get("/api/v1/artifacts/{id}/content", jdbc.queryForObject("select id from core.artifact where storage_key=?", UUID.class, stored.storageKey()))
                        .with(SecurityMockMvcRequestPostProcessors.jwt().jwt(jwt -> jwt.subject("result-owner")).authorities(() -> "ROLE_VIEWER")))
                .andExpect(status().isOk());
        mvc.perform(get("/api/v1/artifacts/{id}/content", jdbc.queryForObject("select id from core.artifact where storage_key=?", UUID.class, stored.storageKey()))
                        .with(SecurityMockMvcRequestPostProcessors.jwt().jwt(jwt -> jwt.subject("another-user")).authorities(() -> "ROLE_VIEWER")))
                .andExpect(status().isNotFound());
        assertTrue(jdbc.queryForObject("select count(*) from core.audit_event where action in ('finding.read','artifact.downloaded')",Integer.class)>=2);
        var changedDuplicate = new ProcessorResultController.Result(claimed.executionId(), "worker-r3", "{\"summary\":{},\"observations\":[{\"scene_id\":\"test\"}],\"runtimeMs\":8}", List.of(artifact), List.of(finding));
        assertThrows(ResultPersistenceService.JobExecutionConflictException.class, () -> results.persist(submitted.id(), changedDuplicate));
    }

    @Test void resultPersistenceFailureRollsBackArtifactMetadataAndLeavesJobRunning() throws Exception {
        UUID area = area("checksum-owner");
        var submitted = job(area, "checksum-key-" + UUID.randomUUID());
        var claimed = jobs.claim("worker-r3");
        assertEquals(submitted.id(), claimed.id());
        var stored = store.put("job-" + submitted.id(), "water", "blob.bin", "application/octet-stream", new ByteArrayInputStream(new byte[]{1,2,3}), 100);
        var good = new ProcessorResultController.Artifact(stored.storageKey(), stored.sha256(), stored.byteSize(), stored.mediaType(), "blob.bin");
        var invalidFinding = new ProcessorResultController.Finding("invalid", "exploratory", null, "{}", 1.5,
                "{}", "test", "1", List.of(new ProcessorResultController.Evidence(stored.storageKey(), null, null, null, null, null, "raster", stored.sha256(), "{}")));
        var result = new ProcessorResultController.Result(claimed.executionId(), "worker-r3", "{}", List.of(good), List.of(invalidFinding));
        assertThrows(IllegalArgumentException.class, () -> results.persist(submitted.id(), result));
        assertEquals("RUNNING", jobs.get(submitted.id()).state());
        assertEquals(0, jdbc.queryForObject("select count(*) from core.artifact where storage_key=?", Integer.class, stored.storageKey()));
        assertEquals(0, jdbc.queryForObject("select count(*) from core.processor_result where execution_id=?", Integer.class, claimed.executionId()));
    }

    @Test void staleExecutionCannotPublishAndFailureRetriesOnlyItsOwnExecution() {
        UUID area = area("stale-owner");
        var submitted = job(area, "stale-key-" + UUID.randomUUID());
        var claimed = jobs.claim("worker-r3");
        assertEquals(submitted.id(), claimed.id());
        var stale = new ProcessorResultController.Result(UUID.randomUUID(), "worker-r3", "{}", List.of(), List.of());
        assertThrows(ResultPersistenceService.JobExecutionConflictException.class, () -> results.persist(submitted.id(), stale));
        jobs.fail(submitted.id(), claimed.executionId(), "worker-r3", "TEMPORARY_FAILURE", true);
        assertEquals("RETRY_WAIT", jobs.get(submitted.id()).state());
        assertEquals("FAILED", jdbc.queryForObject("select status from core.analysis_execution where id=?", String.class, claimed.executionId()));
        assertThrows(JobService.JobConflictException.class, () -> jobs.fail(submitted.id(), UUID.randomUUID(), "worker-r3", "TEMPORARY_FAILURE", true));
        jdbc.update("update core.analysis_job set available_at=now() where id=?", submitted.id());
        var retried = jobs.claim("worker-r3");
        assertEquals(submitted.id(), retried.id());
        assertNotEquals(claimed.executionId(), retried.executionId());
        assertThrows(JobService.JobConflictException.class, () -> jobs.fail(submitted.id(), claimed.executionId(), "worker-r3", "LATE_FAILURE", true));
    }

    @Test void abandonedLeaseIsFencedAndRecoveredForRetry() {
        UUID area = area("recovery-owner");
        var submitted = job(area, "recovery-key-" + UUID.randomUUID());
        var claimed = jobs.claim("worker-r3");
        assertEquals(submitted.id(), claimed.id());
        jdbc.update("update core.analysis_job set lease_until=now()-interval '1 second' where id=?", submitted.id());
        assertEquals(1, jobs.recoverExpired());
        assertEquals("RETRY_WAIT", jobs.get(submitted.id()).state());
        assertEquals("ABANDONED", jdbc.queryForObject("select status from core.analysis_execution where id=?", String.class, claimed.executionId()));
        assertThrows(ResultPersistenceService.JobExecutionConflictException.class,
                () -> results.persist(submitted.id(), new ProcessorResultController.Result(claimed.executionId(), "worker-r3", "{}", List.of(), List.of())));
    }

    @Test void analystRoleCanCreateAreaButViewerCannotAndWgs84BoundsAreEnforced() throws Exception {
        mvc.perform(post("/api/v1/areas").with(SecurityMockMvcRequestPostProcessors.jwt().authorities(() -> "ROLE_VIEWER"))
                        .contentType("application/json").content("{\"name\":\"restricted\",\"geometry\":" + POLYGON + "}"))
                .andExpect(status().isForbidden());
        String outside = "{\"type\":\"Polygon\",\"coordinates\":[[[181,9],[182,9],[182,10],[181,10],[181,9]]]}";
        mvc.perform(post("/api/v1/areas").with(SecurityMockMvcRequestPostProcessors.jwt().authorities(() -> "ROLE_ANALYST"))
                        .contentType("application/json").content("{\"name\":\"bad-bounds\",\"geometry\":" + outside + "}"))
                .andExpect(status().isUnprocessableEntity());
    }

    private UUID area(String owner) {
        UUID id = UUID.randomUUID();
        jdbc.update("insert into core.area_of_interest(id,name,boundary,created_by) values(?,?,ST_Multi(ST_SetSRID(ST_GeomFromGeoJSON(?),4326)),?)", id, "integration", POLYGON, owner);
        return id;
    }
    private JobService.JobReceipt job(UUID area, String key) {
        var receipt=jobs.submit("water", area, key, "v1", Map.of("threshold", 0), "test-correlation");
        jdbc.update("insert into water.analysis_request(job_id,area_id,start_date,end_date,created_by) values(?,?,'2025-03-12','2025-03-22','test-owner') on conflict do nothing",receipt.id(),area);
        return receipt;
    }
}
