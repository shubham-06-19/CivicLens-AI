package ai.civiclens.jobs;

import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.time.OffsetDateTime;
import java.util.HexFormat;
import java.util.Map;
import java.util.UUID;

@Service
public class JobService {
 private final JdbcTemplate jdbc; private final ObjectMapper json;
 public JobService(JdbcTemplate jdbc, ObjectMapper json){this.jdbc=jdbc;this.json=json;}
 @Transactional
 public JobReceipt submit(String domain, UUID areaId, String key, String version, Map<String,Object> params, String correlation) {
  if(key==null || key.length()<8 || key.length()>128) throw new IllegalArgumentException("Invalid Idempotency-Key");
  String canonical=domain+"|"+areaId+"|"+version+"|"+params;
  String hash=sha256(canonical);
  var existing=jdbc.query("select id,request_hash,state from core.analysis_job where domain=? and idempotency_key=?",(r,n)->new JobReceipt(r.getObject(1,UUID.class),r.getString(2),r.getString(3)),domain,key);
  if(!existing.isEmpty()) { var row=existing.get(0); if(!row.requestHash().equals(hash)) throw new JobConflictException(); return row; }
  UUID id=UUID.randomUUID();
  final String payload;
  try { payload=json.writeValueAsString(Map.of("parameterVersion",version,"parameters",params)); }
  catch(com.fasterxml.jackson.core.JsonProcessingException ex){ throw new IllegalArgumentException("Analysis parameters are not serializable",ex); }
  jdbc.update("insert into core.analysis_job(id,domain,operation,area_id,state,idempotency_key,request_hash,deadline_at,input,correlation_id) values(?,?,?,?,'QUEUED',?,?,?,?::jsonb,?)",id,domain,"analysis",areaId,key,hash,OffsetDateTime.now().plusHours(1),payload,correlation);
  return new JobReceipt(id,hash,"QUEUED");
 }
 @Transactional public void cancel(UUID id){int n=jdbc.update("update core.analysis_job set state=case when state='QUEUED' then 'CANCELLED' else 'CANCEL_REQUESTED' end,cancel_requested_at=now(),updated_at=now() where id=? and state in ('QUEUED','RUNNING','RETRY_WAIT')",id); if(n==0) throw new JobConflictException();}
 public JobView get(UUID id){return jdbc.queryForObject("select id,state,progress,attempt,created_at,error_code from core.analysis_job where id=?",(r,n)->new JobView(r.getObject(1,UUID.class),r.getString(2),r.getInt(3),r.getInt(4),r.getObject(5,OffsetDateTime.class),r.getString(6)),id);}
 @Transactional public ClaimedJob claim(String worker){return jdbc.query("select id,domain,operation,input,attempt from core.analysis_job where state in ('QUEUED','RETRY_WAIT') and available_at<=now() and cancel_requested_at is null and deadline_at>now() order by priority desc,available_at,created_at for update skip locked limit 1",rs->{if(!rs.next())return null;UUID id=rs.getObject(1,UUID.class),execution=UUID.randomUUID();int attempt=rs.getInt(5)+1;jdbc.update("update core.analysis_job set state='RUNNING',attempt=?,lease_owner=?,lease_until=now()+interval '60 seconds',heartbeat_at=now(),updated_at=now() where id=?",attempt,worker,id);jdbc.update("insert into core.analysis_execution(id,job_id,attempt,worker_id,status) values(?,?,?,?,'RUNNING')",execution,id,attempt,worker);return new ClaimedJob(id,execution,rs.getString(2),rs.getString(3),rs.getString(4),attempt);});}
 @Transactional public void complete(UUID id, UUID executionId, String worker, String resultJson) {
  jdbc.update("update core.analysis_execution set status='SUCCEEDED',finished_at=now(),runtime_metadata=?::jsonb where id=? and job_id=?",resultJson,executionId,id);
  int changed=jdbc.update("update core.analysis_job set state='SUCCEEDED',progress=100,lease_owner=null,lease_until=null,updated_at=now() where id=? and state='RUNNING' and lease_owner=? and exists(select 1 from core.analysis_execution where id=? and job_id=?)",id,worker,executionId,id);
  if(changed!=1)throw new JobConflictException();
 }
 @Transactional public void fail(UUID id,String worker,String safeCode,boolean retryable) {
  var row=jdbc.queryForObject("select attempt,max_attempts,deadline_at from core.analysis_job where id=? and state='RUNNING' and lease_owner=? for update",(r,n)->new Object[]{r.getInt(1),r.getInt(2),r.getObject(3,OffsetDateTime.class)},id,worker);
  if(row==null)throw new JobConflictException(); int attempt=(int)row[0],max=(int)row[1];OffsetDateTime deadline=(OffsetDateTime)row[2];
  boolean retry=retryable&&attempt<max&&deadline.isAfter(OffsetDateTime.now());
  jdbc.update("update core.analysis_job set state=?,available_at=case when ? then now()+ (? * interval '1 second') else available_at end,error_code=?,lease_owner=null,lease_until=null,updated_at=now() where id=?",retry?"RETRY_WAIT":"FAILED",retry,Math.min(300,5L*(1L<<Math.min(6,attempt-1))),safeCode,id);
 }
 @Transactional public int recoverExpired() {
  return jdbc.update("update core.analysis_job set state=case when attempt<max_attempts and deadline_at>now() then 'RETRY_WAIT' else 'FAILED' end,available_at=case when attempt<max_attempts and deadline_at>now() then now()+interval '5 seconds' else available_at end,error_code='LEASE_EXPIRED',lease_owner=null,lease_until=null,updated_at=now() where state='RUNNING' and lease_until<now() and cancel_requested_at is null");
 }
 @Transactional public int enforceDeadlines() {
  return jdbc.update("update core.analysis_job set state='FAILED',error_code='TIMEOUT',lease_owner=null,lease_until=null,updated_at=now() where state in ('QUEUED','RUNNING','RETRY_WAIT') and deadline_at<=now()");
 }
 private static String sha256(String s){try{return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(s.getBytes(StandardCharsets.UTF_8)));}catch(Exception e){throw new IllegalStateException(e);}}
 public record JobReceipt(UUID id,String requestHash,String state){} public record JobView(UUID id,String state,int progress,int attempt,OffsetDateTime createdAt,String errorCode){} public record ClaimedJob(UUID id,UUID executionId,String domain,String operation,String input,int attempt){}
 public static class JobConflictException extends RuntimeException{}
}
