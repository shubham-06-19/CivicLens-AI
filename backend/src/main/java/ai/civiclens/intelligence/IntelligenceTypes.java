package ai.civiclens.intelligence;

import com.fasterxml.jackson.databind.JsonNode;
import java.time.LocalDate;
import java.util.List;
import java.util.UUID;

public final class IntelligenceTypes {
    private IntelligenceTypes() {}
    public record Request(String question, UUID areaId, List<String> domains, LocalDate from, LocalDate to, List<UUID> additionalAreaIds) {
        public Request(String question,UUID areaId,List<String> domains,LocalDate from,LocalDate to){this(question,areaId,domains,from,to,List.of());}
    }
    public record Source(UUID evidenceId, UUID observationId, UUID artifactId, String sourceId,
                         String observedAt, String license, String attribution, String sha256, String mediaType, Long byteSize) {
        public Source(UUID evidenceId,UUID observationId,UUID artifactId,String sourceId,String observedAt,String license){
            this(evidenceId,observationId,artifactId,sourceId,observedAt,license,null,null,null,null);
        }
    }
    public record Finding(UUID id, UUID jobId, UUID areaId, String domain, String type, String status,
                          double coverage, String algorithm, String version, JsonNode values,
                          JsonNode uncertainty, List<Source> sources) {
        public Finding(UUID id,UUID jobId,String domain,String type,String status,double coverage,String algorithm,String version,JsonNode values,JsonNode uncertainty,List<Source> sources){
            this(id,jobId,null,domain,type,status,coverage,algorithm,version,values,uncertainty,sources);
        }
    }
    public record Citation(UUID findingId, UUID jobId, UUID areaId, String domain, String status, double coverage,
                           String algorithm, String version, JsonNode uncertainty, List<Source> sources) {}
    public record Claim(String text, UUID findingId) {}
    public record Answer(UUID id, UUID areaId, List<UUID> areaIds, String question, String mode, String answer,
                         boolean abstained, List<Claim> claims, List<Citation> citations,
                         List<String> limitations, String model, String modelDigest, long inferenceMs) {
        public Answer(UUID id,UUID areaId,String question,String mode,String answer,boolean abstained,List<Claim> claims,List<Citation> citations,List<String> limitations,String model,String modelDigest,long inferenceMs){
            this(id,areaId,List.of(areaId),question,mode,answer,abstained,claims,citations,limitations,model,modelDigest,inferenceMs);
        }
    }
    public record Area(UUID id, String name) {}
    public record HistoryItem(UUID id, String question, String createdAt) {}
}
