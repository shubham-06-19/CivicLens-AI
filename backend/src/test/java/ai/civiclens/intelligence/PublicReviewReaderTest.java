package ai.civiclens.intelligence;

import ai.civiclens.intelligence.IntelligenceTypes.*;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.security.oauth2.server.resource.authentication.JwtAuthenticationToken;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.concurrent.atomic.AtomicReference;
import static org.junit.jupiter.api.Assertions.*;

class PublicReviewReaderTest {
    private final ObjectMapper json = new ObjectMapper();

    @Test void publicReviewAccessUsesCallerTokenAndMatchesFinding() throws Exception {
        UUID finding = UUID.randomUUID(), job = UUID.randomUUID();
        var source = new Source(UUID.randomUUID(), UUID.randomUUID(), null, "image", "2025-01-01", "test");
        var record = new Finding(finding, job, UUID.randomUUID(), "roads", "camera", "exploratory",
            0, "test", "1", json.createObjectNode(), json.createObjectNode(), List.of(source));
        var header = new AtomicReference<String>();
        var server = com.sun.net.httpserver.HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
        server.createContext("/api/v1/roads/analyses/" + job, exchange -> {
            header.set(exchange.getRequestHeaders().getFirst("Authorization"));
            byte[] body = json.writeValueAsBytes(Map.of("observations", List.of(Map.of("findingId",
                finding.toString(), "review", Map.of("status", "CANDIDATE", "candidates", List.of(Map.of("type", "POTHOLE")))))));
            exchange.sendResponseHeaders(200, body.length);
            try (var out = exchange.getResponseBody()) { out.write(body); }
        });
        server.start();
        try {
            var reader = new PublicReviewReader(json, server.getAddress().getPort());
            SecurityContextHolder.clearContext();
            assertTrue(reader.read(record).isEmpty());
            assertNull(header.get());
            var jwt = Jwt.withTokenValue("test-token").header("alg", "none").claim("sub", "owner").build();
            SecurityContextHolder.getContext().setAuthentication(new JwtAuthenticationToken(jwt, List.of(new org.springframework.security.core.authority.SimpleGrantedAuthority("ROLE_VIEWER"))));
            assertTrue(reader.read(record).orElseThrow().contains("1 visible candidates"));
            assertEquals("Bearer test-token", header.get());
            var other = new Finding(UUID.randomUUID(), job, record.areaId(), "roads", "camera", "exploratory",
                0, "test", "1", record.values(), record.uncertainty(), List.of(source));
            assertTrue(reader.read(other).isEmpty());
        } finally {
            SecurityContextHolder.clearContext();
            server.stop(0);
        }
    }

    @Test void onlyExplicitHumanReviewFieldsAreUsed() throws Exception {
        var nutrition = json.readTree("""
            {"reviews":[{"disposition":"CORRECT","comparison":{"status":"HUMAN_REVIEWED",
              "matched":["rice"],"notObserved":["dal"]}}]}
            """);
        assertTrue(PublicReviewReader.nutrition(nutrition).orElseThrow().contains("1 declared items"));
        assertTrue(PublicReviewReader.nutrition(json.readTree("{\"reviews\":[]}")).isEmpty());
        UUID job = UUID.randomUUID();
        var education = json.readTree("""
            [{"jobId":"%s","reviews":[{"disposition":"UNCERTAIN","candidates":[]}]}]
            """.formatted(job));
        assertTrue(PublicReviewReader.education(education, job).orElseThrow().contains("UNCERTAIN"));
        assertTrue(PublicReviewReader.education(education, UUID.randomUUID()).isEmpty());
    }
}
