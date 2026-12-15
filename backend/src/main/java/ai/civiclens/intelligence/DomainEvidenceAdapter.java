package ai.civiclens.intelligence;

import ai.civiclens.intelligence.IntelligenceTypes.Finding;
import java.time.LocalDate;
import java.util.List;
import java.util.Set;

/** Extension point for a domain's public finding schema and scientific limitations. */
public interface DomainEvidenceAdapter {
    String domain();
    Set<String> terms();
    LocalDate observationDate(Finding finding);
    List<String> claims(Finding finding, String metric, boolean compare, LocalDate from, LocalDate to);
    List<String> limitations();
}
