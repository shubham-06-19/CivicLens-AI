package ai.civiclens.intelligence;

import ai.civiclens.intelligence.IntelligenceTypes.Claim;
import java.util.List;

public interface ClaimOrderer {
    record Result(List<Claim> claims, String mode, String model, String digest, long elapsedMs) {}
    Result order(List<Claim> claims);
}
