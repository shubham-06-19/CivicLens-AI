package ai.civiclens.processor;

import com.fasterxml.jackson.annotation.JsonProperty;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;

import java.net.HttpURLConnection;
import java.net.URL;
import java.time.Duration;
import java.time.Instant;
import java.io.InputStream;
import java.util.List;
import java.util.Map;
import java.util.UUID;

@Component
public class ProcessorClient {
    private final RestClient client;
    private final ObjectMapper mapper;
    private final String baseUrl;
    public ProcessorClient(RestClient.Builder builder, ObjectMapper mapper,
            @Value("${civiclens.processor.base-url:http://processor:8000}") String base) {
        this.client = builder.baseUrl(base).build(); this.mapper = mapper; this.baseUrl = base;
    }
    public Accepted submit(ExecutionRequest request, String serviceToken) throws Exception {
        byte[] json = mapper.writeValueAsBytes(request);
        HttpURLConnection connection = (HttpURLConnection) new URL(baseUrl + "/internal/v1/executions").openConnection();
        connection.setRequestMethod("POST");
        connection.setConnectTimeout((int) Duration.ofSeconds(5).toMillis());
        connection.setReadTimeout((int) Duration.ofSeconds(10).toMillis());
        connection.setDoOutput(true);
        connection.setRequestProperty("Authorization", "Bearer " + serviceToken);
        connection.setRequestProperty("Content-Type", "application/json");
        connection.setFixedLengthStreamingMode(json.length);
        try (var output = connection.getOutputStream()) { output.write(json); }
        int status = connection.getResponseCode();
        InputStream response = status >= 400 ? connection.getErrorStream() : connection.getInputStream();
        if (status < 200 || status >= 300) {
            if (response != null) response.close();
            connection.disconnect();
            throw new IllegalStateException("Processor submission returned HTTP " + status);
        }
        try (response) {
            Accepted accepted = mapper.readValue(response, Accepted.class);
            connection.disconnect();
            return accepted;
        }
    }
    public ExecutionResult result(String executionId, String serviceToken) {
        return client.get().uri("/internal/v1/executions/{id}", executionId)
                .header("Authorization", "Bearer " + serviceToken)
                .retrieve().body(ExecutionResult.class);
    }

    public record ExecutionRequest(
            @JsonProperty("execution_id") UUID executionId,
            @JsonProperty("job_id") UUID jobId,
            String domain,
            String operation,
            @JsonProperty("contract_version") String contractVersion,
            @JsonProperty("source_observations") List<Map<String,Object>> sourceObservations,
            @JsonProperty("input_artifacts") List<ArtifactRef> inputArtifacts,
            Map<String,Object> parameters,
            @JsonProperty("deadline_at") Instant deadlineAt,
            @JsonProperty("correlation_id") String correlationId) {}
    public record ArtifactRef(@JsonProperty("artifact_id") String id, String key, String sha256,
            @JsonProperty("media_type") String mediaType,
            @JsonProperty("byte_size") long byteSize) {}
    public record Accepted(@JsonProperty("execution_id") UUID executionId, String state,
            @JsonProperty("correlation_id") String correlationId) {}
    public record ExecutionResult(@JsonProperty("execution_id") UUID executionId,
            @JsonProperty("job_id") UUID jobId, String state,
            @JsonProperty("output_artifacts") List<ProcessorArtifact> outputArtifacts,
            Map<String,Object> result, ProcessingError error,
            @JsonProperty("correlation_id") String correlationId) {}
    public record ProcessorArtifact(@JsonProperty("artifact_id") String artifactId, String key,
            String sha256, @JsonProperty("media_type") String mediaType,
            @JsonProperty("byte_size") long byteSize) {}
    public record ProcessingError(String code,
            @JsonProperty("safe_message") String safeMessage, boolean retryable,
            @JsonProperty("correlation_id") String correlationId) {}
}
