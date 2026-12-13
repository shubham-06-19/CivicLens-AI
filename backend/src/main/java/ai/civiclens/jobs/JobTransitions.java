package ai.civiclens.jobs;

import java.util.EnumSet;
import java.util.Map;
import java.util.Set;

public final class JobTransitions {
 private static final Map<JobState, Set<JobState>> ALLOWED = Map.of(
  JobState.QUEUED, EnumSet.of(JobState.RUNNING,JobState.CANCELLED,JobState.FAILED),
  JobState.RUNNING, EnumSet.of(JobState.RETRY_WAIT,JobState.SUCCEEDED,JobState.FAILED,JobState.CANCEL_REQUESTED),
  JobState.RETRY_WAIT, EnumSet.of(JobState.RUNNING,JobState.CANCELLED,JobState.FAILED),
  JobState.CANCEL_REQUESTED, EnumSet.of(JobState.CANCELLED,JobState.SUCCEEDED,JobState.FAILED),
  JobState.SUCCEEDED, EnumSet.noneOf(JobState.class), JobState.FAILED,EnumSet.noneOf(JobState.class), JobState.CANCELLED,EnumSet.noneOf(JobState.class));
 private JobTransitions(){}
 public static boolean allows(JobState from, JobState to){return ALLOWED.get(from).contains(to);}
 public static void require(JobState from, JobState to){if(!allows(from,to))throw new IllegalStateException("Invalid job transition: "+from+" -> "+to);}
}
