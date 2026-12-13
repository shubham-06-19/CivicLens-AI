package ai.civiclens.common;
import ai.civiclens.jobs.JobService.JobConflictException;
import jakarta.servlet.http.HttpServletRequest;
import org.springframework.http.*;
import org.springframework.web.bind.annotation.*;
import java.net.URI;
import java.util.UUID;
@RestControllerAdvice public class ApiExceptionHandler {
 @ExceptionHandler(JobConflictException.class) ResponseEntity<Problem> conflict(HttpServletRequest r){return problem(HttpStatus.CONFLICT,"JOB_CONFLICT","Job state or idempotency conflict",r);}
 @ExceptionHandler(IllegalArgumentException.class) ResponseEntity<Problem> invalid(HttpServletRequest r){return problem(HttpStatus.UNPROCESSABLE_ENTITY,"VALIDATION_ERROR","Request validation failed",r);}
 private ResponseEntity<Problem> problem(HttpStatus status,String code,String detail,HttpServletRequest req){String c=req.getHeader("X-Correlation-ID");if(c==null)c=UUID.randomUUID().toString();return ResponseEntity.status(status).contentType(MediaType.valueOf("application/problem+json")).body(new Problem(URI.create("about:blank"),status.getReasonPhrase(),status.value(),detail,code,c,false));}
 public record Problem(URI type,String title,int status,String detail,String code,String correlationId,boolean retryable){}
}
