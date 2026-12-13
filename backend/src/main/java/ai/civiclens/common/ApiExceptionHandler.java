package ai.civiclens.common;
import ai.civiclens.jobs.JobService.JobConflictException;
import ai.civiclens.processor.ResultPersistenceService.JobExecutionConflictException;
import jakarta.servlet.http.HttpServletRequest;
import org.springframework.http.*;
import org.springframework.web.bind.annotation.*;
import java.net.URI;
import java.util.UUID;
import java.sql.SQLException;
import org.springframework.core.NestedExceptionUtils;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
@RestControllerAdvice public class ApiExceptionHandler {
 private static final Logger log=LoggerFactory.getLogger(ApiExceptionHandler.class);
 @ExceptionHandler(JobConflictException.class) ResponseEntity<Problem> conflict(HttpServletRequest r){return problem(HttpStatus.CONFLICT,"JOB_CONFLICT","Job state or idempotency conflict",r);}
 @ExceptionHandler(JobExecutionConflictException.class) ResponseEntity<Problem> executionConflict(HttpServletRequest r){return problem(HttpStatus.CONFLICT,"EXECUTION_CONFLICT","Processor execution is stale or already finalized",r);}
 @ExceptionHandler(IllegalArgumentException.class) ResponseEntity<Problem> invalid(HttpServletRequest r){return problem(HttpStatus.UNPROCESSABLE_ENTITY,"VALIDATION_ERROR","Request validation failed",r);}
 @ExceptionHandler(org.springframework.web.server.ResponseStatusException.class) ResponseEntity<Problem> responseStatus(org.springframework.web.server.ResponseStatusException ex,HttpServletRequest r){HttpStatus status=HttpStatus.valueOf(ex.getStatusCode().value());return problem(status,status==HttpStatus.NOT_FOUND?"NOT_FOUND":"REQUEST_REJECTED",status==HttpStatus.NOT_FOUND?"Resource not found":"Request rejected",r);}
 @ExceptionHandler(org.springframework.web.bind.MethodArgumentNotValidException.class) ResponseEntity<Problem> beanValidation(HttpServletRequest r){return problem(HttpStatus.UNPROCESSABLE_ENTITY,"VALIDATION_ERROR","Request validation failed",r);}
 @ExceptionHandler(org.springframework.security.access.AccessDeniedException.class) ResponseEntity<Problem> denied(HttpServletRequest r){return problem(HttpStatus.FORBIDDEN,"FORBIDDEN","Access denied",r);}
 @ExceptionHandler(org.springframework.http.converter.HttpMessageNotReadableException.class) ResponseEntity<Problem> unreadable(HttpServletRequest r){return problem(HttpStatus.UNPROCESSABLE_ENTITY,"VALIDATION_ERROR","Request body is invalid",r);}
 @ExceptionHandler(org.springframework.dao.EmptyResultDataAccessException.class) ResponseEntity<Problem> missing(HttpServletRequest r){return problem(HttpStatus.NOT_FOUND,"NOT_FOUND","Resource not found",r);}
 @ExceptionHandler(org.springframework.dao.DataAccessException.class) ResponseEntity<Problem> databaseUnavailable(org.springframework.dao.DataAccessException ex,HttpServletRequest r){Throwable root=NestedExceptionUtils.getMostSpecificCause(ex);String state=root instanceof SQLException sql?sql.getSQLState():"unknown";log.error("Persistence operation failed; sqlState={}",state);return problem(HttpStatus.SERVICE_UNAVAILABLE,"DEPENDENCY_UNAVAILABLE","Persistence operation failed",r);}
 private ResponseEntity<Problem> problem(HttpStatus status,String code,String detail,HttpServletRequest req){String c=req.getHeader("X-Correlation-ID");if(c==null)c=UUID.randomUUID().toString();return ResponseEntity.status(status).contentType(MediaType.valueOf("application/problem+json")).body(new Problem(URI.create("about:blank"),status.getReasonPhrase(),status.value(),detail,code,c,false));}
 public record Problem(URI type,String title,int status,String detail,String code,String correlationId,boolean retryable){}
}
