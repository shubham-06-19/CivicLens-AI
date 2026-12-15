package ai.civiclens.intelligence;

import ai.civiclens.intelligence.IntelligenceTypes.Finding;
import com.fasterxml.jackson.databind.JsonNode;
import org.springframework.stereotype.Component;
import java.math.BigDecimal;
import java.math.RoundingMode;
import java.time.LocalDate;
import java.util.*;

public final class BatchEvidenceAdapters {
    private BatchEvidenceAdapters() {}
    public abstract static class Base implements DomainEvidenceAdapter {
        protected abstract String datePath();
        public LocalDate observationDate(Finding f) { return date(f.values(),datePath()); }
        public List<String> claims(Finding f,String metric,boolean compare,LocalDate from,LocalDate to) {
            if(compare) return List.of();
            if(metric.equals("coverage")) {
                double c=f.coverage();
                return Double.isFinite(c)&&c>=0&&c<=1?List.of("Stored "+domain()+" valid coverage is "+fmt(c*100)+"%."):List.of();
            }
            return measure(f,metric);
        }
        protected abstract List<String> measure(Finding f,String metric);
        protected static List<String> value(Finding f,String path,String label,String unit) {
            Double n=number(f.values(),path);
            return n==null?List.of():List.of(label+" is "+fmt(n)+" "+unit+".");
        }
        protected static Double number(JsonNode v,String path) {
            if(v==null) return null;
            JsonNode n=v.at(path);
            return n.isNumber()&&Double.isFinite(n.doubleValue())?n.doubleValue():null;
        }
        protected static LocalDate date(JsonNode v,String path) {
            try { return LocalDate.parse(v.at(path).asText().substring(0,10)); }
            catch(RuntimeException ex) { return null; }
        }
        protected static String capitalize(String s) { return s.substring(0,1).toUpperCase(Locale.ROOT)+s.substring(1); }
        protected static String fmt(double n) {
            return BigDecimal.valueOf(n).setScale(4,RoundingMode.HALF_UP).stripTrailingZeros().toPlainString();
        }
    }
    @Component public static class Water extends Base {
        public String domain(){return "water";}
        public Set<String> terms(){return Set.of("water","surface water","water extent","ndwi");}
        protected String datePath(){return "/summary/observation_datetime";}
        public List<String> limitations(){return List.of("Water uses an exploratory NDWI threshold; the AOI is not a validated lake boundary.");}
        protected List<String> measure(Finding f,String metric) {
            if(metric.equals("threshold")) return value(f,"/summary/threshold","Exploratory NDWI threshold","(unitless)");
            if(metric.equals("expansion")||metric.equals("loss")) {
                JsonNode c=f.values().at("/comparison");
                if(!c.path("conservation_identity_valid").asBoolean(false)||number(c,"/comparable_pixels")==null||
                    number(c,"/comparable_pixels")<=0) return List.of();
                return metric.equals("expansion")?value(f,"/comparison/expansion_area_m2","Water expansion on the common valid mask","m²"):
                    value(f,"/comparison/depletion_area_m2","Water depletion on the common valid mask","m²");
            }
            if(metric.equals("count")) return value(f,"/summary/water_pixels","Observed exploratory water pixel count","pixels");
            return metric.equals("summary")?value(f,"/summary/water_area_m2","Observed exploratory surface-water area","m²"):List.of();
        }
        @Override public List<String> claims(Finding f,String metric,boolean compare,LocalDate from,LocalDate to) {
            if(!compare) return super.claims(f,metric,false,from,to);
            JsonNode c=f.values().at("/comparison");
            Double pixels=number(c,"/comparable_pixels"),a=number(c,"/earlier_water_area_m2"),
                b=number(c,"/later_water_area_m2"),net=number(c,"/net_change_m2");
            LocalDate earlier=date(c,"/observation_a/datetime"),later=date(c,"/observation_b/datetime");
            if(!c.path("conservation_identity_valid").asBoolean(false)||pixels==null||pixels<=0||a==null||b==null||net==null||
                earlier==null||later==null||!earlier.isBefore(later)||Math.abs((b-a)-net)>0.000001||
                (from!=null&&!from.equals(earlier))||(to!=null&&!to.equals(later))) return List.of();
            return List.of("The stored Water comparison reports "+fmt(a)+" m² on "+earlier+" and "+fmt(b)+" m² on "+later+
                " on its common valid mask, a net change of "+fmt(net)+" m².");
        }
    }
    @Component public static class Flood extends Base {
        public String domain(){return "flood";}
        public Set<String> terms(){return Set.of("flood","inundation","sar");}
        protected String datePath(){return "/result/analysis/sourceScenes/event/datetime";}
        public List<String> limitations(){return List.of("Flood candidates are exploratory SAR classifications, not confirmed inundation. Independent accuracy validation was not executed.");}
        protected List<String> measure(Finding f,String metric) {
            if(metric.equals("loss")) return value(f,"/result/analysis/potentialWaterLossArea/area_m2","Potential water-loss candidate area","m²");
            if(metric.equals("unresolved")) return value(f,"/result/analysis/unresolvedTransitionArea/area_m2","Unresolved transition area","m²");
            if(metric.equals("count")) return value(f,"/result/analysis/potentialNewInundationArea/pixels","Potential new inundation candidate pixel count","pixels");
            return metric.equals("summary")?value(f,"/result/analysis/potentialNewInundationArea/area_m2","Potential new inundation candidate area","m²"):List.of();
        }
    }
    @Component public static class Heat extends Base {
        public String domain(){return "heat";}
        public Set<String> terms(){return Set.of("heat","surface temperature","land surface temperature","ndvi","vegetation");}
        protected String datePath(){return "/landsat/observation_datetime";}
        public List<String> limitations(){return List.of("Land surface temperature is not air temperature or individual heat exposure. Hotspots are relative to the observed land distribution.");}
        protected List<String> measure(Finding f,String metric) {
            if(metric.equals("ndvi")) return value(f,"/sentinel2/ndvi_statistics/mean","Mean NDVI","(unitless)");
            if(metric.startsWith("ndvi_")) {
                String stat=metric.substring(5);
                return Set.of("mean","median","minimum","maximum","p05","p95").contains(stat)?
                    value(f,"/sentinel2/ndvi_statistics/"+stat,capitalize(stat)+" NDVI","(unitless)"):List.of();
            }
            if(metric.equals("hotspot")) return value(f,"/relative_hotspot/area_m2","Relative surface-temperature hotspot area","m²");
            String stat=metric.equals("summary")?"mean":metric;
            return Set.of("mean","median","minimum","maximum","p05","p95").contains(stat)?
                value(f,"/landsat/temperature_statistics_c/"+stat,capitalize(stat)+" land surface temperature","°C"):List.of();
        }
    }
    @Component public static class Atmosphere extends Base {
        public String domain(){return "atmosphere";}
        public Set<String> terms(){return Set.of("atmosphere","atmospheric","aerosol","aot");}
        protected String datePath(){return "/observation_time_utc";}
        public List<String> limitations(){return List.of("AOT is a column optical measurement, not surface particulate concentration or AQI. Sampling and retrieval uncertainty limit comparisons.");}
        protected List<String> measure(Finding f,String metric) {
            String stat=metric.equals("summary")?"mean":metric;
            if(stat.equals("count")) return value(f,"/statistics/valid_grid_cells","Valid aerosol grid cell count","cells");
            return Set.of("mean","median","minimum","maximum","p95").contains(stat)?
                value(f,"/statistics/"+stat,capitalize(stat)+" aerosol optical thickness","(unitless)"):List.of();
        }
    }
    @Component public static class Nutrition extends Base {
        public String domain(){return "nutrition";}
        public Set<String> terms(){return Set.of("nutrition","meal","meals","food","menu");}
        protected String datePath(){return "/service_date";}
        public List<String> limitations(){return List.of("Food recognition requires human review. Photographs cannot establish consumption, safety or nutritional sufficiency.");}
        protected List<String> measure(Finding f,String metric) {
            if(metric.equals("count")) {
                JsonNode items=f.values().path("declared_menu");
                return items.isArray()?List.of("The declared menu contains "+items.size()+" items."):List.of();
            }
            return metric.equals("summary")&&f.values().has("recognition_status")
                ?List.of("The meal observation requires human review of visible items."):List.of();
        }
        @Override public List<String> claims(Finding f,String metric,boolean compare,LocalDate from,LocalDate to) {
            return compare?List.of():measure(f,metric);
        }
    }
    @Component public static class Roads extends Base {
        public String domain(){return "roads";}
        public Set<String> terms(){return Set.of("roads","road","street imagery","potholes");}
        protected String datePath(){return "/captured_at";}
        public List<String> limitations(){return List.of("Street imagery records camera position and capture date. Visible defect candidates require human review.");}
        protected List<String> measure(Finding f,String metric) {
            LocalDate date=observationDate(f);
            return metric.equals("summary")&&date!=null?List.of("A street image was captured on "+date+". Automated defect detection is unavailable."):List.of();
        }
        @Override public List<String> claims(Finding f,String metric,boolean compare,LocalDate from,LocalDate to) {
            return compare?List.of():measure(f,metric);
        }
    }
    @Component public static class Sanitation extends Base {
        public String domain(){return "sanitation";}
        public Set<String> terms(){return Set.of("sanitation","waste","garbage","overflowing bins");}
        protected String datePath(){return "/captured_at";}
        public List<String> limitations(){return List.of("Visible waste candidates require human review. A camera position does not locate waste or establish quantity or hazards.");}
        protected List<String> measure(Finding f,String metric) {
            LocalDate date=observationDate(f);
            return metric.equals("summary")&&date!=null?List.of("A sanitation image was captured on "+date+". Automated waste detection is unavailable."):List.of();
        }
    }
    @Component public static class Education extends Base {
        public String domain(){return "education";}
        public Set<String> terms(){return Set.of("education","facility inspection","classroom");}
        protected String datePath(){return "/capturedAt";}
        public List<String> limitations(){return List.of("Facility photographs require human review and cannot establish safety, compliance, attendance or educational outcomes.");}
        protected List<String> measure(Finding f,String metric) {
            LocalDate date=observationDate(f);
            return metric.equals("summary")&&date!=null?List.of("A facility photograph was captured on "+date+". Automated defect detection is unavailable."):List.of();
        }
    }
    @Component public static class Development extends Base {
        public String domain(){return "development";}
        public Set<String> terms(){return Set.of("development","built-up","construction","ndbi");}
        protected String datePath(){return "/scenes/1/datetime";}
        public List<String> limitations(){return List.of("Spectral change is exploratory. Bare soil, moisture and seasonal vegetation can resemble built-up change. Construction completion is unverified.");}
        protected List<String> measure(Finding f,String metric) {
            if(!metric.equals("summary")) return List.of();
            return value(f,"/areas_m2/built_up_candidate","Exploratory built-up candidate area","m²");
        }
    }
}
