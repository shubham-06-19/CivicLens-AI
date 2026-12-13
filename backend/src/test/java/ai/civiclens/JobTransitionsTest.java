package ai.civiclens;

import ai.civiclens.jobs.JobState;
import ai.civiclens.jobs.JobTransitions;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class JobTransitionsTest {
 @Test void queuedJobCanStartOrCancel(){assertTrue(JobTransitions.allows(JobState.QUEUED,JobState.RUNNING));assertTrue(JobTransitions.allows(JobState.QUEUED,JobState.CANCELLED));}
 @Test void runningJobCanRetrySucceedFailOrRequestCancellation(){assertTrue(JobTransitions.allows(JobState.RUNNING,JobState.RETRY_WAIT));assertTrue(JobTransitions.allows(JobState.RUNNING,JobState.SUCCEEDED));assertTrue(JobTransitions.allows(JobState.RUNNING,JobState.FAILED));assertTrue(JobTransitions.allows(JobState.RUNNING,JobState.CANCEL_REQUESTED));}
 @Test void terminalStateCannotTransition(){assertFalse(JobTransitions.allows(JobState.SUCCEEDED,JobState.QUEUED));assertThrows(IllegalStateException.class,()->JobTransitions.require(JobState.FAILED,JobState.RUNNING));}
}
