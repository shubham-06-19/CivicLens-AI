package ai.civiclens;

import ai.civiclens.processor.ProcessorClient;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.sun.net.httpserver.HttpServer;
import org.junit.jupiter.api.Test;

import java.net.InetSocketAddress;
import java.time.Instant;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.atomic.AtomicReference;

import static org.junit.jupiter.api.Assertions.*;

class ProcessorClientContractTest {
    private final ObjectMapper mapper = new ObjectMapper().findAndRegisterModules();

    @Test
    void readsProcessorAcceptedAndResultSnakeCaseWithoutLosingIdentity() throws Exception {
        UUID execution = UUID.randomUUID();
        UUID job = UUID.randomUUID();
        var accepted = mapper.readValue("{\"execution_id\":\"" + execution + "\",\"state\":\"ACCEPTED\",\"correlation_id\":\"c-1\"}", ProcessorClient.Accepted.class);
        var result = mapper.readValue("{\"execution_id\":\"" + execution + "\",\"job_id\":\"" + job
                + "\",\"state\":\"SUCCEEDED\",\"output_artifacts\":[],\"result\":{},\"error\":null,\"correlation_id\":\"c-1\"}", ProcessorClient.ExecutionResult.class);
        assertEquals(execution, accepted.executionId());
        assertEquals("c-1", accepted.correlationId());
        assertEquals(execution, result.executionId());
        assertEquals(job, result.jobId());
        assertEquals("c-1", result.correlationId());
    }

    @Test
    void submitsVersionedEnvelopeAsJsonWithTheFrozenSnakeCaseFields() throws Exception {
        UUID execution = UUID.randomUUID();
        UUID job = UUID.randomUUID();
        AtomicReference<String> received = new AtomicReference<>();
        AtomicReference<String> contentType = new AtomicReference<>();
        HttpServer server = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
        server.createContext("/internal/v1/executions", exchange -> {
            received.set(new String(exchange.getRequestBody().readAllBytes(), java.nio.charset.StandardCharsets.UTF_8));
            contentType.set(exchange.getRequestHeaders().getFirst("Content-Type"));
            byte[] response = ("{\"execution_id\":\"" + execution + "\",\"state\":\"ACCEPTED\",\"correlation_id\":\"c-2\"}")
                    .getBytes(java.nio.charset.StandardCharsets.UTF_8);
            exchange.getResponseHeaders().set("Content-Type", "application/json");
            exchange.sendResponseHeaders(202, response.length);
            exchange.getResponseBody().write(response);
            exchange.close();
        });
        server.start();
        try {
            ProcessorClient client = new ProcessorClient(org.springframework.web.client.RestClient.builder(), mapper,
                    "http://127.0.0.1:" + server.getAddress().getPort());
            var request = new ProcessorClient.ExecutionRequest(execution, job, "smoke", "diagnostic", "1.0",
                    List.of(), List.of(), Map.of(), Instant.parse("2026-12-13T15:00:00Z"), "c-2");
            var accepted = client.submit(request, "test-only-token");

            assertEquals(execution, accepted.executionId());
            assertEquals("application/json", contentType.get());
            var body = mapper.readTree(received.get());
            assertEquals(execution.toString(), body.path("execution_id").asText());
            assertEquals(job.toString(), body.path("job_id").asText());
            assertEquals("diagnostic", body.path("operation").asText());
            assertTrue(body.has("deadline_at"));
            assertEquals("c-2", body.path("correlation_id").asText());
        } finally {
            server.stop(0);
        }
    }
}
