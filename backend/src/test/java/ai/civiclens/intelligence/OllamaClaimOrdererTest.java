package ai.civiclens.intelligence;

import ai.civiclens.intelligence.IntelligenceTypes.Claim;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.*;
import java.util.concurrent.atomic.AtomicReference;
import static org.junit.jupiter.api.Assertions.*;

class OllamaClaimOrdererTest {
    private final List<Claim> claims = List.of(new Claim("Water is 3500 m².", UUID.randomUUID()),
        new Claim("Mean surface temperature is 38.4038 °C.", UUID.randomUUID()));
    private final String digest = "a".repeat(64);

    @Test void disabledUnpinnedUnavailableAndRemoteUseFallback() {
        for (var adapter : List.of(
            new OllamaClaimOrderer(new ObjectMapper(), false, "http://127.0.0.1:1", "test", digest),
            new OllamaClaimOrderer(new ObjectMapper(), true, "http://127.0.0.1:1", "test", ""),
            new OllamaClaimOrderer(new ObjectMapper(), true, "http://127.0.0.1:1", "test", digest),
            new OllamaClaimOrderer(new ObjectMapper(), true, "http://example.com", "test", digest))) {
            var result = adapter.order(claims);
            assertEquals("DETERMINISTIC", result.mode());
            assertEquals(claims, result.claims());
            assertNull(result.model());
        }
    }

    @Test void onlyExactPermutationsAreAccepted() throws Exception {
        var server = com.sun.net.httpserver.HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
        var response = new AtomicReference<>("{\"order\":[1,0]}");
        var request = new AtomicReference<String>();
        server.createContext("/api/tags", exchange -> {
            byte[] body = ("{\"models\":[{\"name\":\"test\",\"digest\":\"sha256:" + digest + "\"}]}").getBytes(StandardCharsets.UTF_8);
            exchange.sendResponseHeaders(200, body.length);
            try (var out = exchange.getResponseBody()) { out.write(body); }
        });
        server.createContext("/api/generate", exchange -> {
            request.set(new String(exchange.getRequestBody().readAllBytes(), StandardCharsets.UTF_8));
            byte[] body = new ObjectMapper().writeValueAsBytes(Map.of("response", response.get()));
            exchange.sendResponseHeaders(200, body.length);
            try (var out = exchange.getResponseBody()) { out.write(body); }
        });
        server.start();
        try {
            var adapter = new OllamaClaimOrderer(new ObjectMapper(), true,
                "http://127.0.0.1:" + server.getAddress().getPort(), "test", digest);
            var result = adapter.order(claims);
            assertEquals("LOCAL_MODEL_ORDERED", result.mode());
            assertEquals(List.of(claims.get(1), claims.get(0)), result.claims());
            assertTrue(request.get().contains(claims.getFirst().findingId().toString()));
            for (String invalid : List.of("{\"order\":[0,0]}", "{\"order\":[0,99]}",
                "{\"order\":[0]}", "{\"order\":[0,1],\"text\":\"9999\"}",
                "{\"order\":[0,1.5]}", "{\"order\":[0,1]} garbage", "not json")) {
                response.set(invalid);
                assertEquals("DETERMINISTIC", adapter.order(claims).mode(), invalid);
            }
            response.set("x".repeat(70000));
            assertEquals("DETERMINISTIC", adapter.order(claims).mode());
        } finally { server.stop(0); }
    }

    @Test void timeoutFallsBack() throws Exception {
        var server = com.sun.net.httpserver.HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
        server.createContext("/api/tags", exchange -> {
            byte[] body = ("{\"models\":[{\"name\":\"test\",\"digest\":\"" + digest + "\"}]}").getBytes(StandardCharsets.UTF_8);
            exchange.sendResponseHeaders(200, body.length);
            try (var out = exchange.getResponseBody()) { out.write(body); }
        });
        server.createContext("/api/generate", exchange -> {
            try { Thread.sleep(300); } catch (InterruptedException ex) { Thread.currentThread().interrupt(); }
            exchange.close();
        });
        server.start();
        try {
            var adapter = new OllamaClaimOrderer(new ObjectMapper(), true,
                "http://127.0.0.1:" + server.getAddress().getPort(), "test", digest, Duration.ofMillis(50));
            assertEquals("DETERMINISTIC", adapter.order(claims).mode());
        } finally { server.stop(0); }
    }

    @Test void oversizedContextFallsBackWithoutNetwork() {
        var large = List.of(new Claim("x".repeat(5000), UUID.randomUUID()));
        assertEquals("DETERMINISTIC", new OllamaClaimOrderer(new ObjectMapper(), true,
            "http://127.0.0.1:1", "test", digest).order(large).mode());
    }
}
