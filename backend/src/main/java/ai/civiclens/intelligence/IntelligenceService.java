package ai.civiclens.intelligence;

import ai.civiclens.intelligence.IntelligenceTypes.*;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.http.HttpStatus;
import java.util.*;

@Service
public class IntelligenceService {
    private final IntelligenceRepository repository;
    private final ClaimOrderer orderer;
    private final IntelligenceEngine engine;
    public IntelligenceService(IntelligenceRepository repository,ClaimOrderer orderer,IntelligenceEngine engine) {
        this.repository=repository; this.orderer=orderer; this.engine=engine;
    }
    @Transactional
    public Answer query(Request request,String actor,boolean admin) {
        request=resolveArea(request,actor,admin);
        var plan=engine.resolve(request);
        var areas=scope(request);
        for(UUID area:areas) requireArea(area,actor,admin);
        List<Finding> findings=new ArrayList<>();
        if(plan.refusal()==null) for(UUID area:areas) findings.addAll(repository.findings(area,actor,admin,plan.compare()?null:plan.from(),plan.compare()?null:plan.to()));
        var draft=engine.answer(plan,findings);
        var ordered=orderer.order(draft.claims());
        String text=ordered.claims().isEmpty()?"Insufficient comparable authorized evidence.":
            String.join(" ",ordered.claims().stream().map(Claim::text).toList());
        var answer=new Answer(UUID.randomUUID(),request.areaId(),areas,request.question(),ordered.mode(),text,
            draft.abstained(),ordered.claims(),draft.citations(),draft.limitations(),ordered.model(),ordered.digest(),ordered.elapsedMs());
        repository.save(answer,actor);
        return answer;
    }
    public List<Area> areas(String actor,boolean admin) { return repository.areas(actor,admin); }
    public List<HistoryItem> history(UUID area,String actor,boolean admin) {
        requireArea(area,actor,admin); return repository.history(area,actor,admin);
    }
    public Answer answer(UUID id,String actor,boolean admin) {
        var answer=repository.answer(id,actor,admin).orElseThrow(()->new ResponseStatusException(HttpStatus.NOT_FOUND));
        for(UUID area:answer.areaIds()) requireArea(area,actor,admin);
        return answer;
    }
    private static final java.util.regex.Pattern NAMED_AREA=java.util.regex.Pattern.compile(
        "(?i)\\b(?:in|for|area)\\s+[\"“]([^\"”]{1,160})[\"”]");
    private Request resolveArea(Request request,String actor,boolean admin) {
        if(request==null||request.question()==null||request.question().length()>1000) return request;
        var matcher=NAMED_AREA.matcher(request.question());
        List<String> names=new ArrayList<>();
        while(matcher.find()) names.add(matcher.group(1).trim());
        if(names.isEmpty()) return request;
        var available=repository.areas(actor,admin);
        List<UUID> resolved=new ArrayList<>();
        for(String name:names) {
            var matches=available.stream().filter(a->a.name().equalsIgnoreCase(name)).toList();
            if(matches.size()!=1) throw new IllegalArgumentException("Named area is unavailable or ambiguous");
            resolved.add(matches.getFirst().id());
        }
        if(request.areaId()==null&&resolved.size()==1)
            return new Request(request.question(),resolved.getFirst(),request.domains(),request.from(),request.to(),request.additionalAreaIds());
        if(!scope(request).containsAll(resolved)) throw new IllegalArgumentException("Named area differs from selected scope");
        return request;
    }
    private List<UUID> scope(Request request) {
        var areas=new LinkedHashSet<UUID>(); areas.add(request.areaId());
        if(request.additionalAreaIds()!=null) {
            if(request.additionalAreaIds().size()>3) throw new IllegalArgumentException("Use at most four areas");
            areas.addAll(request.additionalAreaIds());
        }
        if(areas.contains(null)||areas.size()>4) throw new IllegalArgumentException("Use at most four areas");
        return List.copyOf(areas);
    }
    private void requireArea(UUID area,String actor,boolean admin) {
        if(area==null||!repository.canRead(area,actor,admin)) throw new ResponseStatusException(HttpStatus.NOT_FOUND);
    }
    public String report(Answer a) {
        StringBuilder out=new StringBuilder("CivicLens analytical report\n");
        out.append("Query ID: ").append(a.id()).append("\nArea: ").append(a.areaId())
            .append("\nAreas: ").append(a.areaIds()).append("\nQuestion: ").append(safe(a.question())).append("\nMode: ").append(a.mode())
            .append("\n\n").append(a.answer()).append("\n\nLimitations\n");
        a.limitations().forEach(l->out.append("- ").append(l).append('\n'));
        out.append("\nSources\n");
        for(var c:a.citations()) {
            out.append("- ").append(c.domain()).append(" finding ").append(c.findingId())
                .append(" /api/v1/findings/").append(c.findingId())
                .append("; job ").append(c.jobId()).append("; status ").append(c.status())
                .append("; coverage ").append(c.coverage()).append("; algorithm ").append(safe(c.algorithm()))
                .append(" ").append(safe(c.version())).append("; area ").append(c.areaId()).append('\n');
            if(c.uncertainty()!=null) out.append("  Uncertainty ").append(c.uncertainty()).append('\n');
            for(var s:c.sources()) {
                out.append("  Evidence /api/v1/evidence/").append(s.evidenceId());
                if(s.observedAt()!=null) out.append(" observed ").append(s.observedAt());
                if(s.sourceId()!=null) out.append(" source ").append(safe(s.sourceId()));
                if(s.license()!=null) out.append(" license ").append(safe(s.license()));
                if(s.attribution()!=null) out.append(" attribution ").append(safe(s.attribution()));
                if(s.sha256()!=null) out.append(" SHA-256 ").append(safe(s.sha256().trim()));
                if(s.byteSize()!=null) out.append(" bytes ").append(s.byteSize());
                if(s.artifactId()!=null) out.append(" artifact /api/v1/artifacts/").append(s.artifactId()).append("/content");
                out.append('\n');
            }
        }
        return out.toString();
    }
    private static String safe(String value) {
        if(value==null) return "";
        String clean=value.replaceAll("\\p{Cntrl}"," ");
        return clean.substring(0,Math.min(500,clean.length()));
    }
}
