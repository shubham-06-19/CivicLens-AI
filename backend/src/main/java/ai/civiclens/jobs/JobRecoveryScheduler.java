package ai.civiclens.jobs;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;
@Component public class JobRecoveryScheduler {
 private final JobService jobs; public JobRecoveryScheduler(JobService jobs){this.jobs=jobs;}
 @Scheduled(fixedDelayString="${civiclens.jobs.recovery-interval-ms:15000}") public void recover(){jobs.enforceDeadlines();jobs.recoverExpired();}
}
