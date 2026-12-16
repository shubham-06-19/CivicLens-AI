package ai.civiclens.intelligence;

import ai.civiclens.intelligence.IntelligenceTypes.Claim;
import ai.civiclens.intelligence.IntelligenceTypes.Citation;
import java.util.ArrayList;
import java.util.List;
import java.util.Set;
import java.util.stream.Collectors;

/** Accept only the original calculated claims, each linked to an authorized citation. */
final class GroundedAnswerValidator {
    private GroundedAnswerValidator() {}

    static boolean valid(List<Claim> original, List<Claim> proposed, List<Citation> citations) {
        if (proposed == null || original.size() != proposed.size()) return false;
        Set<java.util.UUID> ids = citations.stream()
            .filter(c -> c.findingId() != null && c.sources() != null &&
                c.sources().stream().anyMatch(s -> s.evidenceId() != null && s.observationId() != null))
            .map(Citation::findingId).collect(Collectors.toSet());
        var remaining = new ArrayList<>(original);
        for (Claim claim : proposed) {
            if (claim == null || claim.findingId() == null || !ids.contains(claim.findingId()) ||
                !remaining.remove(claim)) return false;
        }
        return remaining.isEmpty();
    }
}
