package ai.civiclens.geospatial;

import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.*;

import java.util.UUID;

@RestController
@RequestMapping("/api/v1/areas")
public class AreaController {
    private final JdbcTemplate jdbc;
    private final ObjectMapper mapper;
    public AreaController(JdbcTemplate jdbc, ObjectMapper mapper) { this.jdbc = jdbc; this.mapper = mapper; }

    @PreAuthorize("hasAnyRole('ANALYST','ADMIN')")
    @PostMapping
    public Area create(@Valid @RequestBody Request req, Authentication auth,
                       @RequestHeader(value = "X-Correlation-ID", required = false) String correlation) {
        String geometry;
        try { geometry = mapper.writeValueAsString(req.geometry()); }
        catch (Exception ex) { throw new IllegalArgumentException("Invalid AOI GeoJSON", ex); }
        boolean valid;
        try { valid = Boolean.TRUE.equals(jdbc.queryForObject("""
                with input as (select ST_Force2D(ST_SetSRID(ST_GeomFromGeoJSON(?),4326)) g)
                select ST_IsValid(g) and not ST_IsEmpty(g)
                   and GeometryType(g) in ('POLYGON','MULTIPOLYGON')
                   and ST_NPoints(g) between 4 and 5000
                   and ST_XMin(Box3D(g)) >= -180 and ST_XMax(Box3D(g)) <= 180
                   and ST_YMin(Box3D(g)) >= -90 and ST_YMax(Box3D(g)) <= 90
                   and ST_Area(g::geography) <= 2500000000
                  from input
                """, Boolean.class, geometry)); }
        catch (org.springframework.dao.DataAccessException ex) { throw new IllegalArgumentException("Invalid AOI GeoJSON", ex); }
        if (!valid) throw new IllegalArgumentException("AOI must be a valid bounded WGS84 Polygon or MultiPolygon");
        UUID id = UUID.randomUUID();
        jdbc.update("insert into core.area_of_interest(id,name,boundary,created_by) values(?,?,ST_Multi(ST_Force2D(ST_SetSRID(ST_GeomFromGeoJSON(?),4326))),?)",
                id, req.name(), geometry, auth.getName());
        jdbc.update("insert into core.audit_event(id,actor_id,action,resource_type,resource_id,correlation_id) values(?,?,?,?,?,?)",
                UUID.randomUUID(), auth.getName(), "area.created", "area", id.toString(), correlation == null ? UUID.randomUUID().toString() : correlation);
        return new Area(id, req.name(), req.geometry());
    }

    public record Request(@NotBlank @Size(max=160) String name, @jakarta.validation.constraints.NotNull JsonNode geometry) {}
    public record Area(UUID id, String name, JsonNode geometry) {}
}
