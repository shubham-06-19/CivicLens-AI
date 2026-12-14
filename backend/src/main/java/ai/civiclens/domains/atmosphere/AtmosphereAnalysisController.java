package ai.civiclens.domains.atmosphere;

import ai.civiclens.jobs.JobService;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotNull;
import org.springframework.http.ResponseEntity;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;

import java.net.URI;
import java.time.LocalDate;
import java.time.ZoneOffset;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.UUID;

import static org.springframework.http.HttpStatus.NOT_FOUND;

/** Atmosphere-owned API adapter; shared job storage remains the foundation's responsibility. */
@RestController
@RequestMapping("/api/v1/atmosphere")
public class AtmosphereAnalysisController {
    private final JobService jobs;
    private final JdbcTemplate jdbc;
    private final ObjectMapper mapper;

    public AtmosphereAnalysisController(JobService jobs, JdbcTemplate jdbc, ObjectMapper mapper) {
        this.jobs = jobs;
        this.jdbc = jdbc;
        this.mapper = mapper;
    }

    @PreAuthorize("hasAnyRole('ANALYST','ADMIN')")
    @PostMapping("/analyses")
    public ResponseEntity<Accepted> submit(@RequestHeader("Idempotency-Key") String key,
                                           @RequestHeader(value = "X-Correlation-ID", required = false) String correlation,
                                           @Valid @RequestBody AnalysisRequest request,
                                           Authentication auth) {
        validate(request, LocalDate.now(ZoneOffset.UTC));
        boolean admin = auth.getAuthorities().stream().anyMatch(a -> a.getAuthority().equals("ROLE_ADMIN"));
        var areas = jdbc.query("""
                select ST_AsGeoJSON(boundary),ST_XMin(Box3D(boundary)),ST_YMin(Box3D(boundary)),
                       ST_XMax(Box3D(boundary)),ST_YMax(Box3D(boundary))
                  from core.area_of_interest where id=? and (created_by=? or ?)
                """, (rs, row) -> new AreaBounds(parseGeometry(rs.getString(1)),
                rs.getDouble(2), rs.getDouble(3), rs.getDouble(4), rs.getDouble(5)),
                request.areaId(), auth.getName(), admin);
        if (areas.isEmpty()) throw new ResponseStatusException(NOT_FOUND);
        AreaBounds area = areas.getFirst();
        Map<String, Object> parameters = new LinkedHashMap<>();
        parameters.put("product", request.product());
        parameters.put("observationDate", request.observationDate().toString());
        if (request.comparisonDate() != null) parameters.put("comparisonDate", request.comparisonDate().toString());
        parameters.put("bbox", new double[]{area.west(), area.south(), area.east(), area.north()});
        parameters.put("aoiGeometry", area.geometry());
        String trace = correlation == null || correlation.isBlank() ? UUID.randomUUID().toString() : correlation;
        var receipt = jobs.submit("atmosphere", request.areaId(), key, "atmosphere-v1", parameters, trace);
        jdbc.update("""
                insert into core.audit_event(id,actor_id,action,resource_type,resource_id,correlation_id)
                values(?,?,?,?,?,?)
                """, UUID.randomUUID(), auth.getName(), "atmosphere.analysis.submitted", "analysis_job",
                receipt.id().toString(), trace);
        return ResponseEntity.accepted().location(URI.create("/api/v1/jobs/" + receipt.id()))
                .body(new Accepted(receipt.id(), receipt.state(), "/api/v1/jobs/" + receipt.id(), trace));
    }

    @PreAuthorize("hasAnyRole('ANALYST','ADMIN')")
    @GetMapping("/products")
    public Map<String, Object> products() {
        return Map.of("products", java.util.List.of(Map.of(
                "id", "AEROSOL_OPTICAL_THICKNESS",
                "provider", "S5P-PAL",
                "measurement", "aerosol optical thickness",
                "unit", "dimensionless",
                "available", true,
                "status", "exploratory_poc",
                "limitations", "Not a surface concentration, AQI, or street-level exposure.")),
                "unavailable", java.util.List.of("NO2", "SO2", "CO", "O3", "AAI", "CAMS_PM25", "CAMS_PM10", "INSAT3DS_FOG"));
    }

    static void validate(AnalysisRequest request, LocalDate today) {
        if (request == null || request.areaId() == null) throw new IllegalArgumentException("areaId is required");
        if (!"AEROSOL_OPTICAL_THICKNESS".equals(request.product()))
            throw new IllegalArgumentException("Only the verified AOT product is currently supported");
        if (request.observationDate() == null || request.observationDate().isAfter(today))
            throw new IllegalArgumentException("observationDate must be a non-future ISO date");
        if (request.comparisonDate() != null && (request.comparisonDate().isAfter(today)
                || Math.abs(java.time.temporal.ChronoUnit.DAYS.between(request.observationDate(), request.comparisonDate())) > 366))
            throw new IllegalArgumentException("comparisonDate must be non-future and within 366 days");
    }

    private JsonNode parseGeometry(String value) {
        try { return mapper.readTree(value); }
        catch (java.io.IOException ex) { throw new IllegalStateException("Stored AOI geometry is invalid", ex); }
    }

    public record AnalysisRequest(@NotNull UUID areaId, @NotNull LocalDate observationDate,
                                  LocalDate comparisonDate, @NotNull String product) {}
    public record Accepted(UUID jobId, String state, String statusUrl, String correlationId) {}
    private record AreaBounds(JsonNode geometry, double west, double south, double east, double north) {}
}
