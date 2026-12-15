package ai.civiclens.intelligence;

import ai.civiclens.intelligence.IntelligenceTypes.*;
import org.springframework.http.*;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.*;
import java.nio.charset.StandardCharsets;
import java.util.*;

@RestController
@RequestMapping("/api/v1/intelligence")
@PreAuthorize("hasAnyRole('VIEWER','ANALYST','REVIEWER','ADMIN')")
public class IntelligenceController {
    private final IntelligenceService service;
    public IntelligenceController(IntelligenceService service) { this.service=service; }
    @GetMapping("/areas")
    public List<Area> areas(Authentication auth) { return service.areas(auth.getName(),admin(auth)); }
    @PostMapping("/queries")
    public Answer query(@RequestBody Request request,Authentication auth) {
        return service.query(request,auth.getName(),admin(auth));
    }
    @GetMapping("/queries")
    public List<HistoryItem> history(@RequestParam UUID areaId,Authentication auth) {
        return service.history(areaId,auth.getName(),admin(auth));
    }
    @GetMapping("/queries/{id}")
    public Answer answer(@PathVariable UUID id,Authentication auth) {
        return service.answer(id,auth.getName(),admin(auth));
    }
    @GetMapping(value="/queries/{id}/report",produces="text/plain;charset=UTF-8")
    public ResponseEntity<byte[]> report(@PathVariable UUID id,Authentication auth) {
        var answer=service.answer(id,auth.getName(),admin(auth));
        return ResponseEntity.ok().contentType(new MediaType("text","plain",StandardCharsets.UTF_8))
            .header(HttpHeaders.CONTENT_DISPOSITION,"attachment; filename=\"civiclens-"+id+".txt\"")
            .header(HttpHeaders.CACHE_CONTROL,"private, no-store")
            .body(service.report(answer).getBytes(StandardCharsets.UTF_8));
    }
    private boolean admin(Authentication auth) {
        return auth.getAuthorities().stream().anyMatch(a->a.getAuthority().equals("ROLE_ADMIN"));
    }
}
