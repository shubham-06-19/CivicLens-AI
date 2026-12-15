package ai.civiclens.processor;

import com.fasterxml.jackson.databind.ObjectMapper;
import java.util.*;

public final class ResultMappingSupport {
    private ResultMappingSupport() {}
    public static List<ProcessorResultController.Evidence> artifactEvidence(List<ProcessorResultController.Artifact> artifacts,
            String kindPrefix, ObjectMapper mapper) {
        return artifacts.stream().map(a -> new ProcessorResultController.Evidence(a.storageKey(),null,null,null,null,null,
                kindPrefix + a.name(),a.sha256(),"{}")).toList();
    }
    @SuppressWarnings("unchecked")
    public static List<Map<String,Object>> maps(Object value) {
        if (!(value instanceof List<?> list)) return List.of();
        return list.stream().filter(Map.class::isInstance).map(x -> (Map<String,Object>)x).toList();
    }
    public static String json(ObjectMapper mapper,Object value) {
        try { return mapper.writeValueAsString(value == null ? Map.of() : value); }
        catch(Exception ex) { throw new IllegalArgumentException("Unable to serialize domain processor result",ex); }
    }
    public static ProcessorResultController.Evidence source(Map<String,Object> source,String providerKey,String idKey,
            String dateKey,String licenseKey,String attribution,String kind,ObjectMapper mapper) {
        Object id=source.get(idKey),date=source.get(dateKey);
        if (id == null || date == null) throw new IllegalArgumentException("Processor result is missing source observation provenance");
        String provider=Objects.toString(source.get(providerKey),"unknown provider");
        String license=Objects.toString(source.get(licenseKey),"TERMS_REVIEW_REQUIRED");
        return new ProcessorResultController.Evidence(null,provider,id.toString(),date.toString(),license,attribution,kind,null,json(mapper,source));
    }
}
