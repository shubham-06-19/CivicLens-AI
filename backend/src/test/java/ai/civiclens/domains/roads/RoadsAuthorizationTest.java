package ai.civiclens.domains.roads;

import ai.civiclens.jobs.JobService;
import ai.civiclens.application.CivicLensApplication;
import ai.civiclens.security.SecurityConfig;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.test.context.ContextConfiguration;
import org.springframework.test.context.TestExecutionListeners;
import org.springframework.test.context.support.DependencyInjectionTestExecutionListener;
import org.springframework.test.context.web.ServletTestExecutionListener;
import org.springframework.security.test.context.support.WithSecurityContextTestExecutionListener;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.context.annotation.Bean;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.context.annotation.Import;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.test.context.support.WithMockUser;
import org.springframework.test.web.servlet.MockMvc;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@WebMvcTest(RoadsAnalysisController.class)
@ContextConfiguration(classes=CivicLensApplication.class)
@Import({SecurityConfig.class,RoadsAuthorizationTest.Stubs.class})
@TestExecutionListeners(listeners={DependencyInjectionTestExecutionListener.class,ServletTestExecutionListener.class,
        WithSecurityContextTestExecutionListener.class}, mergeMode=TestExecutionListeners.MergeMode.REPLACE_DEFAULTS)
class RoadsAuthorizationTest {
    @Autowired MockMvc mvc;
    @TestConfiguration static class Stubs {
        @Bean JdbcTemplate jdbc() { return new JdbcTemplate() {
            @Override public void afterPropertiesSet() { /* Authorization must reject before any SQL. */ }
        }; }
        @Bean JobService jobs(ObjectMapper mapper) { return new JobService(null,mapper); }
    }
    private static final String ID="00000000-0000-0000-0000-000000000001";

    @Test void unauthenticatedRequestsAreRejected() throws Exception {
        mvc.perform(get("/api/v1/roads/areas")).andExpect(status().isUnauthorized());
    }
    @Test @WithMockUser(roles="VIEWER") void viewerCannotSubmit() throws Exception {
        mvc.perform(post("/api/v1/roads/analyses").header("Idempotency-Key","test-key-123")
                .contentType("application/json").content("""
                {"areaId":"00000000-0000-0000-0000-000000000001","startDate":"2020-01-01",
                 "endDate":"2021-01-01","sourceMode":"CACHE","maxImages":20}
                """)).andExpect(status().isForbidden());
    }
    @Test @WithMockUser(roles="ANALYST") void analystCannotPublishReviewerDecisions() throws Exception {
        mvc.perform(put("/api/v1/roads/observations/"+ID+"/review").contentType("application/json")
                .content("{\"status\":\"UNCERTAIN\",\"candidates\":[],\"expectedVersion\":0}"))
                .andExpect(status().isForbidden());
    }
}
