package ai.civiclens.intelligence;

import ai.civiclens.intelligence.IntelligenceTypes.*;
import java.util.*;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class GroundedAnswerValidatorTest {
    private final UUID id = UUID.randomUUID();
    private final Claim claim = new Claim("Observed area is 3500 m².", id);
    private final Source source = new Source(UUID.randomUUID(), UUID.randomUUID(), null,
        "scene", "2025-03-22", "license");
    private final Citation citation = new Citation(id, UUID.randomUUID(), UUID.randomUUID(), "water",
        "exploratory", .2, "ndwi", "1", null, List.of(source));

    @Test void acceptsOnlyUnchangedCitedClaims() {
        assertTrue(GroundedAnswerValidator.valid(List.of(claim), List.of(claim), List.of(citation)));
        assertFalse(GroundedAnswerValidator.valid(List.of(claim),
            List.of(new Claim("Observed area is 9999 m².", id)), List.of(citation)));
        assertFalse(GroundedAnswerValidator.valid(List.of(claim),
            List.of(new Claim(claim.text(), UUID.randomUUID())), List.of(citation)));
        assertFalse(GroundedAnswerValidator.valid(List.of(claim), List.of(claim), List.of()));
    }

    @Test void rejectsDuplicateOmittedOrUncitedClaims() {
        var other = new Claim("Other", id);
        assertFalse(GroundedAnswerValidator.valid(List.of(claim, other), List.of(claim, claim), List.of(citation)));
        var noObservation = new Source(UUID.randomUUID(), null, null, "scene", null, null);
        var incomplete = new Citation(id, UUID.randomUUID(), null, "water", "exploratory", 0,
            "ndwi", "1", null, List.of(noObservation));
        assertFalse(GroundedAnswerValidator.valid(List.of(claim), List.of(claim), List.of(incomplete)));
    }
}
