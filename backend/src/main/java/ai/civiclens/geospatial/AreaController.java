package ai.civiclens.geospatial;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.*;
import java.util.UUID;

@RestController @RequestMapping("/api/v1/areas")
public class AreaController {
 private final JdbcTemplate jdbc; public AreaController(JdbcTemplate jdbc){this.jdbc=jdbc;}
 @PostMapping public Area create(@RequestBody Request req, Authentication auth){
  UUID id=UUID.randomUUID();
  jdbc.queryForObject("select ST_IsValid(ST_Multi(ST_SetSRID(ST_GeomFromGeoJSON(?),4326))) and GeometryType(ST_GeomFromGeoJSON(?)) in ('POLYGON','MULTIPOLYGON')",Boolean.class,req.geometry(),req.geometry());
  jdbc.update("insert into core.area_of_interest(id,name,boundary,created_by) values(?,?,ST_Multi(ST_SetSRID(ST_GeomFromGeoJSON(?),4326)),?)",id,req.name(),req.geometry(),auth.getName());
  return new Area(id,req.name(),"EPSG:4326");
 }
 public record Request(@NotBlank @Size(max=160) String name,@NotBlank String geometry){}
 public record Area(UUID id,String name,String crs){}
}
