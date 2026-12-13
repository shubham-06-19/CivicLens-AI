package ai.civiclens;

import ai.civiclens.jobs.JobService;
import ai.civiclens.application.CivicLensApplication;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;
import org.junit.jupiter.api.condition.EnabledIfSystemProperty;
import org.springframework.transaction.annotation.Transactional;
import java.time.OffsetDateTime;import java.util.Map;import java.util.UUID;
import static org.junit.jupiter.api.Assertions.*;

@SpringBootTest(classes=CivicLensApplication.class,webEnvironment=SpringBootTest.WebEnvironment.MOCK)
@EnabledIfSystemProperty(named="civiclens.db.integration",matches="true")
class PostgresFoundationTest {
 @Autowired JdbcTemplate jdbc; @Autowired JobService jobs;
 @Test @Transactional void migrationsAndJobIdempotencyClaimAndCancelWork(){
  assertTrue(jdbc.queryForObject("select count(*) from public.flyway_schema_history where success",Integer.class)>=2);
  UUID area=UUID.randomUUID();jdbc.update("insert into core.area_of_interest(id,name,boundary,created_by) values(?,?,ST_Multi(ST_GeomFromText('POLYGON((0 0,1 0,1 1,0 1,0 0))',4326)),?)",area,"test","test-user");
  var created=jobs.submit("water",area,"integration-key-01","water-v1",Map.of("threshold",0),"corr-1");
  var replay=jobs.submit("water",area,"integration-key-01","water-v1",Map.of("threshold",0),"corr-2");
  assertEquals(created.id(),replay.id());assertEquals("QUEUED",replay.state());
  assertNotNull(jobs.claim("it-worker"));assertEquals("RUNNING",jobs.get(created.id()).state());
  jobs.cancel(created.id());assertEquals("CANCEL_REQUESTED",jobs.get(created.id()).state());
 }
}
