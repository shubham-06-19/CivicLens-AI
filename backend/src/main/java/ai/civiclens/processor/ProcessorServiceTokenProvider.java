package ai.civiclens.processor;

import com.fasterxml.jackson.annotation.JsonProperty;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;
import org.springframework.util.LinkedMultiValueMap;
import org.springframework.web.client.RestClient;

import java.time.Instant;

/** Obtains a short-lived client-credentials token for the private processor API. */
@Component
public class ProcessorServiceTokenProvider {
    private final RestClient client;
    private final String tokenUrl;
    private final String clientId;
    private final String clientSecret;
    private volatile CachedToken cached;

    public ProcessorServiceTokenProvider(RestClient.Builder builder,
            @Value("${civiclens.processor.token-url:http://keycloak:8080/realms/civiclens/protocol/openid-connect/token}") String tokenUrl,
            @Value("${civiclens.processor.client-id:}") String clientId,
            @Value("${civiclens.processor.client-secret:}") String clientSecret) {
        this.client = builder.build(); this.tokenUrl = tokenUrl; this.clientId = clientId; this.clientSecret = clientSecret;
    }

    public String accessToken() {
        CachedToken token = cached;
        if (token != null && token.expiresAt().isAfter(Instant.now().plusSeconds(15))) return token.value();
        synchronized (this) {
            token = cached;
            if (token != null && token.expiresAt().isAfter(Instant.now().plusSeconds(15))) return token.value();
            if (clientId.isBlank() || clientSecret.isBlank()) throw new IllegalStateException("Processor OIDC client is not configured");
            var form = new LinkedMultiValueMap<String,String>(); form.add("grant_type", "client_credentials");
            TokenResponse response = client.post().uri(tokenUrl).contentType(MediaType.APPLICATION_FORM_URLENCODED)
                    .headers(headers -> headers.setBasicAuth(clientId, clientSecret)).body(form)
                    .retrieve().body(TokenResponse.class);
            if (response == null || response.accessToken() == null || response.accessToken().isBlank())
                throw new IllegalStateException("Processor OIDC token response is invalid");
            cached = new CachedToken(response.accessToken(), Instant.now().plusSeconds(Math.max(1, response.expiresIn() - 30)));
            return cached.value();
        }
    }

    private record CachedToken(String value, Instant expiresAt) {}
    private record TokenResponse(@JsonProperty("access_token") String accessToken,
            @JsonProperty("expires_in") long expiresIn) {}
}
