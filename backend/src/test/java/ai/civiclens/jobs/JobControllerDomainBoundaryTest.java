package ai.civiclens.jobs;

import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.assertThrows;

class JobControllerDomainBoundaryTest {
    @Test void domainOwnedSubmissionsCannotUseTheGenericJobEndpoint() {
        var controller = new JobController(null, null);
        for (String domain : new String[]{"sanitation", "education", "development"}) {
            assertThrows(IllegalArgumentException.class,
                () -> controller.submit(domain, "test-key", null, null, null));
        }
    }
}
