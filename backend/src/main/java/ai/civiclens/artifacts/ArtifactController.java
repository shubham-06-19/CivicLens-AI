package ai.civiclens.artifacts;

import org.springframework.core.io.InputStreamResource;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.*;

import java.io.InputStream;
import java.util.Map;
import java.util.UUID;

@RestController
@RequestMapping("/api/v1/artifacts")
public class ArtifactController {
    private final JdbcTemplate jdbc;
    private final ArtifactStore store;
    public ArtifactController(JdbcTemplate jdbc, ArtifactStore store) { this.jdbc = jdbc; this.store = store; }

    @PreAuthorize("hasAnyRole('VIEWER','ANALYST','REVIEWER','ADMIN')")
    @GetMapping("/{id}/content")
    public ResponseEntity<InputStreamResource> content(@PathVariable UUID id, Authentication auth,
            @RequestHeader(value="X-Correlation-ID", required=false) String correlation) throws Exception {
        Map<String,Object> row;
        try {
            row = jdbc.queryForMap("""
                    select a.storage_key,a.sha256,a.byte_size,a.media_type
                      from core.artifact a join core.analysis_job_artifact ja on ja.artifact_id=a.id
                      join core.analysis_job j on j.id=ja.job_id join core.area_of_interest area on area.id=j.area_id
                     where a.id=? and (area.created_by=? or ?)
                    """, id, auth.getName(), auth.getAuthorities().stream().anyMatch(a -> a.getAuthority().equals("ROLE_ADMIN")));
        } catch (org.springframework.dao.EmptyResultDataAccessException ex) {
            throw new org.springframework.web.server.ResponseStatusException(org.springframework.http.HttpStatus.NOT_FOUND);
        }
        String key = (String) row.get("storage_key");
        InputStream input;
        try { input = store.get(key); } catch (Exception ex) { throw new org.springframework.web.server.ResponseStatusException(org.springframework.http.HttpStatus.NOT_FOUND); }
        jdbc.update("insert into core.audit_event(id,actor_id,action,resource_type,resource_id,correlation_id) values(?,?,?,?,?,?)",
                UUID.randomUUID(), auth.getName(), "artifact.downloaded", "artifact", id.toString(), correlation == null ? UUID.randomUUID().toString() : correlation);
        return ResponseEntity.ok()
                .contentType(MediaType.parseMediaType((String) row.get("media_type")))
                .contentLength(((Number) row.get("byte_size")).longValue())
                .header("X-Content-SHA256", ((String) row.get("sha256")).trim())
                .header(HttpHeaders.CACHE_CONTROL, "private, no-store")
                .body(new InputStreamResource(input));
    }
}
