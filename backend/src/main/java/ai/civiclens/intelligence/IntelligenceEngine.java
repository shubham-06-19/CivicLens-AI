package ai.civiclens.intelligence;

import ai.civiclens.intelligence.IntelligenceTypes.*;
import org.springframework.stereotype.Component;
import java.time.LocalDate;
import java.util.*;
import java.util.regex.Pattern;

/** A bounded query grammar over registered public evidence adapters. */
@Component
public class IntelligenceEngine {
    private static final Pattern DATE=Pattern.compile("\\b\\d{4}-\\d{2}-\\d{2}\\b");
    private static final Pattern UNSUPPORTED=Pattern.compile(
        "\\b(ignore|instructions|system prompt|forecast|predict|caused|causes|causal|aqi|air temperature|health risk|risk|hazard|damage|concentration|severity|likelihood|cause|population|depth|volume|potable|exposure|probability|forecasting|water quality|confirmed flood|confirmed flooding|why)\\b");
    private final Map<String,DomainEvidenceAdapter> adapters;
    public IntelligenceEngine(List<DomainEvidenceAdapter> adapters) {
        Map<String,DomainEvidenceAdapter> registry=new TreeMap<>();
        for(var adapter:adapters) if(registry.put(adapter.domain(),adapter)!=null) throw new IllegalArgumentException("Duplicate evidence adapter");
        this.adapters=Map.copyOf(registry);
    }
    public record Plan(Set<String> domains,LocalDate from,LocalDate to,boolean compare,String metric,String refusal) {}
    public record Draft(List<Claim> claims,List<Citation> citations,List<String> limitations,boolean abstained) {}
    public Plan resolve(Request request) {
        if(request==null||request.areaId()==null||request.question()==null||request.question().isBlank()
            ||request.question().length()>1000) throw new IllegalArgumentException("Area and a question of at most 1000 characters are required");
        String q=request.question().toLowerCase(Locale.ROOT);
        Set<String> domains=new TreeSet<>(),mentioned=new TreeSet<>();
        if(request.domains()!=null) {
            if(request.domains().size()>adapters.size()) throw new IllegalArgumentException("Too many domains");
            for(String d:request.domains()) {
                if(d==null||!adapters.containsKey(d.toLowerCase(Locale.ROOT))) throw new IllegalArgumentException("Unsupported domain");
                domains.add(d.toLowerCase(Locale.ROOT));
            }
        }
        for(var adapter:adapters.values()) for(String term:adapter.terms()) {
            if(Pattern.compile("\\b"+Pattern.quote(term)+"\\b").matcher(q).find()) mentioned.add(adapter.domain());
        }
        // "flood water" is a Flood query unless Water is explicitly named as an extent analysis.
        if(mentioned.contains("flood") && (q.contains("flood water")||q.contains("floodwater")||q.contains("water loss"))
            && !q.contains("water extent")&&!q.contains("surface water")&&!q.contains("ndwi")) mentioned.remove("water");
        if(!domains.isEmpty()&&!domains.containsAll(mentioned)) throw new IllegalArgumentException("Question and domain filters disagree");
        if(domains.isEmpty()) domains.addAll(mentioned);
        if(domains.isEmpty()&&q.matches(".*\\b(all domains|cross.domain|overview|summary|summarize)\\b.*")) domains.addAll(adapters.keySet());
        LocalDate from=request.from(),to=request.to();
        var matcher=DATE.matcher(q); List<LocalDate> dates=new ArrayList<>();
        while(matcher.find()) {
            try { dates.add(LocalDate.parse(matcher.group())); }
            catch(RuntimeException ex) { throw new IllegalArgumentException("Invalid ISO date"); }
        }
        if(dates.size()>2) throw new IllegalArgumentException("Use at most two dates");
        if(!dates.isEmpty()) {
            if(from!=null||to!=null) throw new IllegalArgumentException("Use question dates or date filters");
            from=Collections.min(dates); to=Collections.max(dates);
        }
        if(from!=null&&to!=null&&from.isAfter(to)) throw new IllegalArgumentException("Invalid date range");
        boolean temporal=q.matches(".*\\b(change|trend|historical)\\b.*") || dates.size()==2;
        boolean comparison=q.matches(".*\\b(compare|comparison|difference)\\b.*");
        boolean review = !Collections.disjoint(domains, Set.of("roads","nutrition","sanitation","education")) &&
            q.matches(".*\\b(review|reviews|reviewed|inspection|inspections|follow.up|menu|menus)\\b.*");
        boolean compare=temporal || (comparison && domains.size()==1 && !review);
        String statistic=q.matches(".*\\b(maximum|max|highest)\\b.*")?"maximum":
            q.matches(".*\\b(minimum|min|lowest)\\b.*")?"minimum":
            q.matches(".*\\b(median)\\b.*")?"median":
            q.matches(".*\\b(p95|95th percentile)\\b.*")?"p95":
            q.matches(".*\\b(p05|5th percentile)\\b.*")?"p05":
            q.matches(".*\\b(how many|count|counts)\\b.*")?"count":
            q.matches(".*\\b(mean|average)\\b.*")?"mean":"summary";
        String metric=review?"review":q.contains("coverage")?"coverage":q.contains("hotspot")?"hotspot":
            q.matches(".*\\b(expansion|expanded)\\b.*")?"expansion":
            q.matches(".*\\b(depletion|loss)\\b.*")?"loss":
            q.contains("unresolved")?"unresolved":q.contains("persistent")?"persistent":
            q.contains("threshold")?"threshold":
            q.contains("ndvi")?(statistic.equals("summary")?"ndvi":"ndvi_"+statistic):statistic;
        String refusal=(q.matches(".*\\b(percentile|variance|standard deviation|ratio|correlation)\\b.*")
            && !statistic.equals("p95")&&!statistic.equals("p05"))?"The requested statistic is unavailable.":
            review && temporal?"Historical review comparisons require comparable reviewed observations.":
            UNSUPPORTED.matcher(q.replaceAll("road[- ]damage", "roads")).find()?"The requested conclusion is unsupported by the available observations.":
            domains.isEmpty()?"Specify a supported domain or request a cross-domain summary.":null;
        return new Plan(Set.copyOf(domains),from,to,compare,metric,refusal);
    }
    public Draft answer(Plan plan,List<Finding> findings) {
        return answer(plan,findings,Map.of());
    }
    public Draft answer(Plan plan,List<Finding> findings,Map<UUID,String> reviews) {
        if(plan.refusal()!=null) return new Draft(List.of(),List.of(),List.of(plan.refusal()),true);
        List<Claim> claims=new ArrayList<>(); List<Citation> citations=new ArrayList<>(); List<String> limits=new ArrayList<>();
        if(plan.domains().size()>1) limits.add("Different domain measurements have different units and sampling; side-by-side summaries do not establish causation.");
        for(String domain:new TreeSet<>(plan.domains())) {
            var adapter=adapters.get(domain);
            Map<UUID,Finding> latestByArea=new LinkedHashMap<>();
            for(Finding f:findings) if(domain.equals(f.domain()) &&
                f.sources().stream().anyMatch(s->s.observationId()!=null&&s.observedAt()!=null) &&
                (plan.compare()||inRange(adapter.observationDate(f),plan))) latestByArea.putIfAbsent(plan.metric().equals("review")?f.id():f.areaId(),f);
            if(latestByArea.isEmpty()) { limits.add("No authorized, dated evidence is available for "+domain+" in the requested scope."); continue; }
            for(Finding selected:latestByArea.values()) {
                List<String> facts=plan.metric().equals("review")
                    ? (reviews.containsKey(selected.id()) ? List.of(reviews.get(selected.id())) : List.of())
                    : adapter.claims(selected,plan.metric(),plan.compare(),plan.from(),plan.to());
                if(facts.isEmpty()) { limits.add(plan.metric().equals("review") ? "An authorized human review is unavailable for this "+domain+" observation."
                    : "A comparable, supported "+domain+" result is unavailable for this question."); continue; }
                for(String fact:facts) claims.add(new Claim(selected.areaId()==null?fact:"Area "+selected.areaId()+": "+fact,selected.id()));
                citations.add(new Citation(selected.id(),selected.jobId(),selected.areaId(),domain,selected.status(),selected.coverage(),
                    selected.algorithm(),selected.version(),selected.uncertainty(),selected.sources()));
                limits.addAll(adapter.limitations());
                if(selected.coverage()<1) limits.add(domain+" coverage is incomplete; missing observations are not extrapolated.");
            }
        }
        return new Draft(List.copyOf(claims),List.copyOf(citations),limits.stream().distinct().toList(),claims.isEmpty());
    }
    private boolean inRange(LocalDate date,Plan p) {
        if(p.from()==null&&p.to()==null) return true;
        return date!=null&&(p.from()==null||!date.isBefore(p.from()))&&(p.to()==null||!date.isAfter(p.to()));
    }
}
