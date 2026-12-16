package ai.civiclens.intelligence;

import ai.civiclens.intelligence.IntelligenceTypes.Finding;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.security.oauth2.server.resource.authentication.JwtAuthenticationToken;
import org.springframework.stereotype.Component;
import java.net.URI;
import java.net.http.*;
import java.time.Duration;
import java.util.Optional;
import java.util.UUID;

/** Reads reviews through the domain's authorized public API using the caller's token. */
@Component
class PublicReviewReader implements IntelligenceService.ReviewReader {
    private final ObjectMapper json;
    private final URI base;
    private final java.util.concurrent.Semaphore slot = new java.util.concurrent.Semaphore(1);
    private final HttpClient http = HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(1))
        .followRedirects(HttpClient.Redirect.NEVER).build();

    @Autowired
    PublicReviewReader(ObjectMapper json, @Value("${server.port:8080}") int port) {
        this.json = json;
        this.base = URI.create("http://127.0.0.1:" + port);
    }

    public Optional<String> read(Finding finding) {
        var auth = SecurityContextHolder.getContext().getAuthentication();
        if (!(auth instanceof JwtAuthenticationToken jwt) || !auth.isAuthenticated()) return Optional.empty();
        if (!slot.tryAcquire()) return Optional.empty();
        String token = jwt.getToken().getTokenValue();
        try {
            return switch (finding.domain()) {
                case "roads" -> {
                    String path = "/api/v1/roads/analyses/" + finding.jobId();
                    yield roads(get(path, token), finding).map(text -> text + " Review record " + path + ".");
                }
                case "nutrition" -> {
                    UUID observation = uuid(finding.values().path("observation_id"));
                    if (observation == null) yield Optional.empty();
                    var data = get("/api/v1/nutrition/observations/" + observation, token);
                    if (!finding.jobId().toString().equals(data.path("jobId").asText())) yield Optional.empty();
                    yield nutrition(data).map(text -> text + " Review record /api/v1/nutrition/observations/" + observation + ".");
                }
                case "education" -> {
                    UUID facility = uuid(finding.values().path("facilityId"));
                    if (facility == null) yield Optional.empty();
                    var rows = get("/api/v1/education/facilities/" + facility + "/inspections", token);
                    yield education(rows, finding.jobId()).map(text ->
                        text + " Review record /api/v1/education/facilities/" + facility + "/inspections.");
                }
                case "sanitation" -> {
                    if (finding.areaId() == null) yield Optional.empty();
                    var runs = get("/api/v1/sanitation/runs?areaId=" + finding.areaId(), token);
                    yield sanitation(runs, finding, token);
                }
                default -> Optional.empty();
            };
        } catch (InterruptedException ex) {
            Thread.currentThread().interrupt();
            return Optional.empty();
        } catch (Exception ex) {
            return Optional.empty();
        } finally {
            slot.release();
        }
    }

    private Optional<String> sanitation(JsonNode runs, Finding finding, String token) throws Exception {
        if (!runs.isArray()) return Optional.empty();
        for (var run : runs) {
            if (!finding.jobId().toString().equals(run.path("jobId").asText())) continue;
            UUID runId = uuid(run.path("runId"));
            if (runId == null) return Optional.empty();
            var detail = get("/api/v1/sanitation/runs/" + runId, token);
            if (!finding.jobId().toString().equals(detail.path("jobId").asText())) return Optional.empty();
            String source = finding.values().path("source_id").asText("");
            String sha = finding.values().path("sha256").asText("");
            for (var observation : detail.path("observations")) {
                var details = observation.path("details");
                if (source.isBlank() || sha.isBlank() || !source.equals(observation.path("sourceId").asText()) ||
                    !sha.equals(details.path("sha256").asText())) continue;
                var review = observation.path("reviews").path(0);
                String status = review.path("status").asText();
                if (!java.util.Set.of("CANDIDATE", "NO_VISIBLE_WASTE", "UNCERTAIN", "UNUSABLE").contains(status) ||
                    !review.path("candidates").isArray()) return Optional.empty();
                return Optional.of("The latest sanitation review recorded " + status +
                    " with " + count(review.path("candidates")) + " visible candidates.");
            }
        }
        return Optional.empty();
    }

    static Optional<String> roads(JsonNode data, Finding finding) {
        for (var observation : data.path("observations")) {
            if (!finding.id().toString().equals(observation.path("findingId").asText())) continue;
            var review = observation.path("review");
            String status = review.path("status").asText();
            if (!java.util.Set.of("CANDIDATE", "NO_VISIBLE_DEFECT", "UNCERTAIN", "NOT_ROAD_SCENE").contains(status) ||
                !review.path("candidates").isArray())
                return Optional.empty();
            return Optional.of("The latest Roads review recorded " + status + " with " +
                count(review.path("candidates")) + " visible candidates.");
        }
        return Optional.empty();
    }

    static Optional<String> nutrition(JsonNode data) {
        var review = data.path("reviews").path(0);
        String disposition = review.path("disposition").asText();
        var comparison = review.path("comparison");
        if (!java.util.Set.of("CONFIRM", "CORRECT", "DEFER").contains(disposition)) return Optional.empty();
        if ("DEFER".equals(disposition)) return Optional.of("The latest meal review deferred menu comparison.");
        if (!"HUMAN_REVIEWED".equals(comparison.path("status").asText()) ||
            !comparison.path("matched").isArray() || !comparison.path("notObserved").isArray()) return Optional.empty();
        return Optional.of("The latest human meal review matched " + count(comparison.path("matched")) +
            " declared items and did not observe " + count(comparison.path("notObserved")) +
            " declared items. This does not establish consumption or absence.");
    }

    static Optional<String> education(JsonNode rows, UUID job) {
        for (var row : rows) {
            if (!job.toString().equals(row.path("jobId").asText())) continue;
            var review = row.path("reviews").path(0);
            String disposition = review.path("disposition").asText();
            if (!java.util.Set.of("CANDIDATE", "NO_VISIBLE_DEFECT", "UNCERTAIN").contains(disposition) ||
                !review.path("candidates").isArray())
                return Optional.empty();
            return Optional.of("The latest Education review recorded " + disposition + " with " +
                count(review.path("candidates")) + " visible candidates. Structural safety is unverified.");
        }
        return Optional.empty();
    }

    private static int count(JsonNode node) { return node.isArray() ? node.size() : 0; }
    private static UUID uuid(JsonNode node) {
        try { return UUID.fromString(node.asText()); }
        catch (IllegalArgumentException ex) { return null; }
    }
    private JsonNode get(String path, String token) throws Exception {
        var request = HttpRequest.newBuilder(base.resolve(path)).timeout(Duration.ofSeconds(2))
            .header("Authorization", "Bearer " + token).GET().build();
        var response = http.send(request, info -> new LimitedResponseBody(524288));
        if (response.statusCode() != 200 || response.body().length > 524288)
            throw new IllegalStateException("Review unavailable");
        return json.readTree(response.body());
    }
}
