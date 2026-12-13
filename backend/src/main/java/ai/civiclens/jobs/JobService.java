package ai.civiclens.jobs;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.annotation.JsonProperty;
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
  String canonical=domain+"|"+areaId+"|"+version+"|"+canonicalJson(params);
  String hash=sha256(canonical);
  var existing=jdbc.query("select id,request_hash,state from core.analysis_job where domain=? and idempotency_key=?",(r,n)->new JobReceipt(r.getObject(1,UUID.class),r.getString(2),r.getString(3)),domain,key);
  if(!existing.isEmpty()) { var row=existing.get(0); if(!row.requestHash().equals(hash)) throw new JobConflictException(); return row; }
  UUID id=UUID.randomUUID();
  final String payload;
  try { payload=json.writeValueAsString(Map.of("parameterVersion",version,"parameters",params)); }
  catch(com.fasterxml.jackson.core.JsonProcessingException ex){ throw new IllegalArgumentException("Analysis parameters are not serializable",ex); }
  int inserted=jdbc.update("insert into core.analysis_job(id,domain,operation,area_id,state,idempotency_key,request_hash,deadline_at,input,correlation_id) values(?,?,?,?,'QUEUED',?,?,?,?::jsonb,?) on conflict(domain,idempotency_key) do nothing",id,domain,"analysis",areaId,key,hash,OffsetDateTime.now().plusHours(1),payload,correlation);
  if(inserted==0){var concurrent=jdbc.queryForObject("select id,request_hash,state from core.analysis_job where domain=? and idempotency_key=?",(r,n)->new JobReceipt(r.getObject(1,UUID.class),r.getString(2),r.getString(3)),domain,key);if(!concurrent.requestHash().equals(hash))throw new JobConflictException();return concurrent;}
  return new JobReceipt(id,hash,"QUEUED");
 }
 @Transactional public void cancel(UUID id){int n=jdbc.update("update core.analysis_job set state=case when state='QUEUED' then 'CANCELLED' else 'CANCEL_REQUESTED' end,cancel_requested_at=now(),updated_at=now() where id=? and state in ('QUEUED','RUNNING','RETRY_WAIT')",id); if(n==0) throw new JobConflictException();}
 public JobView get(UUID id){return jdbc.queryForObject("select id,state,progress,attempt,created_at,error_code,correlation_id from core.analysis_job where id=?",(r,n)->{String code=r.getString(6);java.util.Map<String,Object> problem=code==null?null:java.util.Map.of("type","about:blank","title","Analysis failed","status",500,"detail","Processing did not complete","code",code,"correlationId",r.getString(7),"retryable",false);return new JobView(r.getObject(1,UUID.class),r.getString(2),r.getInt(3),r.getInt(4),r.getObject(5,OffsetDateTime.class),problem);},id);}
 @Transactional public ClaimedJob claim(String worker){return jdbc.query("select id,domain,operation,input,attempt,correlation_id,deadline_at from core.analysis_job where state in ('QUEUED','RETRY_WAIT') and available_at<=now() and cancel_requested_at is null and deadline_at>now() order by priority desc,available_at,created_at for update skip locked limit 1",rs->{if(!rs.next())return null;UUID id=rs.getObject(1,UUID.class),execution=UUID.randomUUID();int attempt=rs.getInt(5)+1;OffsetDateTime deadline=rs.getObject(7,OffsetDateTime.class);jdbc.update("update core.analysis_job set state='RUNNING',attempt=?,lease_epoch=lease_epoch+1,lease_owner=?,lease_until=now()+interval '60 seconds',heartbeat_at=now(),updated_at=now() where id=?",attempt,worker,id);jdbc.update("insert into core.analysis_execution(id,job_id,attempt,worker_id,status) values(?,?,?,?,'RUNNING')",execution,id,attempt,worker);return new ClaimedJob(id,execution,rs.getString(2),rs.getString(3),rs.getString(4),attempt,rs.getString(6),deadline.toInstant());});}
 @Transactional public void complete(UUID id, UUID executionId, String worker, String resultJson) {
  int execution=jdbc.update("update core.analysis_execution set status='SUCCEEDED',finished_at=now(),runtime_metadata=?::jsonb where id=? and job_id=? and worker_id=? and status='RUNNING'",resultJson,executionId,id,worker);
  int changed=jdbc.update("update core.analysis_job set state='SUCCEEDED',progress=100,lease_owner=null,lease_until=null,updated_at=now() where id=? and state='RUNNING' and lease_owner=? and exists(select 1 from core.analysis_execution where id=? and job_id=? and attempt=core.analysis_job.attempt)",id,worker,executionId,id);
  if(changed!=1 || execution!=1)throw new JobConflictException();
 }
 @Transactional public void fail(UUID id,UUID executionId,String worker,String safeCode,boolean retryable) {
  if(safeCode==null||!safeCode.matches("[A-Z0-9_]{1,80}"))throw new IllegalArgumentException("Invalid processor error code");
  var rows=jdbc.query("select j.attempt,j.max_attempts,j.deadline_at,e.attempt,j.state from core.analysis_job j join core.analysis_execution e on e.job_id=j.id where j.id=? and e.id=? and j.state in ('RUNNING','CANCEL_REQUESTED') and j.lease_owner=? and e.worker_id=? and e.status='RUNNING' for update of j,e",(r,n)->new Object[]{r.getInt(1),r.getInt(2),r.getObject(3,OffsetDateTime.class),r.getInt(4),r.getString(5)},id,executionId,worker,worker);
  if(rows.isEmpty())throw new JobConflictException(); Object[] row=rows.getFirst(); int attempt=(int)row[0],max=(int)row[1];OffsetDateTime deadline=(OffsetDateTime)row[2];
  if((int)row[3]!=attempt)throw new JobConflictException();
  if("CANCEL_REQUESTED".equals(row[4])){jdbc.update("update core.analysis_execution set status='CANCELLED',finished_at=now() where id=?",executionId);jdbc.update("update core.analysis_job set state='CANCELLED',lease_owner=null,lease_until=null,updated_at=now() where id=?",id);return;}
  jdbc.update("update core.analysis_execution set status='FAILED',finished_at=now(),error_code=? where id=? and status='RUNNING'",safeCode,executionId);
  boolean retry=retryable&&attempt<max&&deadline.isAfter(OffsetDateTime.now());
  long base=Math.min(300,5L*(1L<<Math.min(6,attempt-1))); long delay=retry?base+(long)(Math.random()*Math.max(1,base/4)):0;
  jdbc.update("update core.analysis_job set state=?,available_at=case when ? then now()+ (? * interval '1 second') else available_at end,error_code=?,lease_owner=null,lease_until=null,updated_at=now() where id=? and state='RUNNING' and attempt=?",retry?"RETRY_WAIT":"FAILED",retry,delay,safeCode,id,attempt);
 }
 @Transactional public int recoverExpired() {
  jdbc.update("update core.analysis_execution e set status='CANCELLED',finished_at=now() from core.analysis_job j where e.job_id=j.id and j.state='CANCEL_REQUESTED' and j.lease_until<now() and e.attempt=j.attempt and e.status='RUNNING'");
  jdbc.update("update core.analysis_job set state='CANCELLED',lease_owner=null,lease_until=null,updated_at=now() where state='CANCEL_REQUESTED' and (lease_until<now() or deadline_at<=now())");
  jdbc.update("update core.analysis_execution e set status='ABANDONED',finished_at=now(),error_code='LEASE_EXPIRED' from core.analysis_job j where e.job_id=j.id and j.state='RUNNING' and j.lease_until<now() and e.attempt=j.attempt and e.status='RUNNING'");
  return jdbc.update("update core.analysis_job set state=case when attempt<max_attempts and deadline_at>now() then 'RETRY_WAIT' else 'FAILED' end,available_at=case when attempt<max_attempts and deadline_at>now() then now()+interval '5 seconds' else available_at end,error_code='LEASE_EXPIRED',lease_owner=null,lease_until=null,updated_at=now() where state='RUNNING' and lease_until<now() and cancel_requested_at is null");
 }
 @Transactional public int enforceDeadlines() {
  jdbc.update("update core.analysis_execution e set status='TIMED_OUT',finished_at=now(),error_code='TIMEOUT' from core.analysis_job j where e.job_id=j.id and j.state in ('QUEUED','RUNNING','RETRY_WAIT') and j.deadline_at<=now() and e.attempt=j.attempt and e.status='RUNNING'");
  return jdbc.update("update core.analysis_job set state='FAILED',error_code='TIMEOUT',lease_owner=null,lease_until=null,updated_at=now() where state in ('QUEUED','RUNNING','RETRY_WAIT') and deadline_at<=now()");
 }
 private static String sha256(String s){try{return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(s.getBytes(StandardCharsets.UTF_8)));}catch(Exception e){throw new IllegalStateException(e);}}
 private String canonicalJson(Object value){try{return canonicalNode(json.valueToTree(value));}catch(Exception ex){throw new IllegalArgumentException("Analysis parameters are not serializable",ex);}}
 private String canonicalNode(com.fasterxml.jackson.databind.JsonNode node){if(node==null||node.isNull())return "null";if(node.isObject()){var fields=new java.util.TreeMap<String,com.fasterxml.jackson.databind.JsonNode>();node.fields().forEachRemaining(e->fields.put(e.getKey(),e.getValue()));StringBuilder b=new StringBuilder("{");boolean first=true;for(var e:fields.entrySet()){if(!first)b.append(',');first=false;try{b.append(json.writeValueAsString(e.getKey()));}catch(Exception ex){throw new IllegalStateException(ex);}b.append(':').append(canonicalNode(e.getValue()));}return b.append('}').toString();}if(node.isArray()){StringBuilder b=new StringBuilder("[");for(int i=0;i<node.size();i++){if(i>0)b.append(',');b.append(canonicalNode(node.get(i)));}return b.append(']').toString();}return node.toString();}
 public record JobReceipt(UUID id,String requestHash,String state){} public record JobView(@JsonProperty("jobId") UUID id,String state,int progress,int attempt,OffsetDateTime createdAt,@JsonProperty("error") java.util.Map<String,Object> error){} public record ClaimedJob(UUID id,UUID executionId,String domain,String operation,String input,int attempt,String correlationId,java.time.Instant deadlineAt){}
 public static class JobConflictException extends RuntimeException{}
}
