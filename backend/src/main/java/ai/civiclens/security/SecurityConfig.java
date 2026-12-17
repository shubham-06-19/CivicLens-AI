package ai.civiclens.security;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.security.config.Customizer;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.annotation.method.configuration.EnableMethodSecurity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.oauth2.core.*;
import org.springframework.security.oauth2.jwt.*;
import org.springframework.security.web.SecurityFilterChain;
import org.springframework.security.oauth2.server.resource.authentication.JwtAuthenticationConverter;
import org.springframework.core.convert.converter.Converter;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import java.util.stream.Collectors;

@Configuration @EnableMethodSecurity
public class SecurityConfig {
    @Bean
    SecurityFilterChain api(HttpSecurity http, Converter<Jwt, org.springframework.security.authentication.AbstractAuthenticationToken> authenticationConverter) throws Exception {
        return http.sessionManagement(session -> session.sessionCreationPolicy(
                org.springframework.security.config.http.SessionCreationPolicy.STATELESS))
                .csrf(csrf -> csrf.disable())
                .authorizeHttpRequests(auth -> auth.requestMatchers("/actuator/health/**","/internal/v1/**").permitAll().anyRequest().authenticated())
                .oauth2ResourceServer(oauth -> oauth.jwt(jwt -> jwt.jwtAuthenticationConverter(authenticationConverter))).build();
    }

    @Bean Converter<Jwt, org.springframework.security.authentication.AbstractAuthenticationToken> jwtAuthenticationConverter(@Value("${civiclens.security.principal-claim:sub}") String principalClaim){
        JwtAuthenticationConverter converter=new JwtAuthenticationConverter();
        converter.setPrincipalClaimName(principalClaim);
        converter.setJwtGrantedAuthoritiesConverter(jwt -> {
            Object raw=jwt.getClaims().get("roles");
            if(!(raw instanceof java.util.Collection<?> roles)) return java.util.List.of();
            return roles.stream().map(Object::toString).filter(r->java.util.Set.of("viewer","analyst","reviewer","admin").contains(r))
                    .map(r->new SimpleGrantedAuthority("ROLE_"+r.toUpperCase())).collect(Collectors.toList());
        });
        return converter;
    }

    @Bean
    JwtDecoder jwtDecoder(@Value("${civiclens.security.issuer-uri:}") String issuer,
                          @Value("${civiclens.security.jwk-set-uri:}") String jwkSetUri,
                          @Value("${civiclens.security.audience:civiclens-api}") String audience) {
        if (issuer == null || issuer.isBlank()) return token -> { throw new JwtException("OIDC issuer is not configured"); };
        NimbusJwtDecoder decoder = jwkSetUri == null || jwkSetUri.isBlank()
                ? JwtDecoders.fromIssuerLocation(issuer)
                : NimbusJwtDecoder.withJwkSetUri(jwkSetUri).build();
        OAuth2TokenValidator<Jwt> defaults = JwtValidators.createDefaultWithIssuer(issuer);
        decoder.setJwtValidator(jwt -> {
            OAuth2TokenValidatorResult result = defaults.validate(jwt);
            if (result.hasErrors()) return result;
            return jwt.getAudience().contains(audience) ? OAuth2TokenValidatorResult.success()
                    : OAuth2TokenValidatorResult.failure(new OAuth2Error("invalid_token", "Invalid audience", null));
        });
        return decoder;
    }
}
