package ai.civiclens.domains.heat;

import java.time.LocalDate;
import java.time.temporal.ChronoUnit;
import java.util.Map;

/** Heat-owned validation for parameters passed through the common analysis request. */
public record HeatParameters(LocalDate startDate, LocalDate endDate, double temperaturePercentile,
                             double vegetationPercentile, double maximumUncertaintyK,
                             int maximumTemporalOffsetDays) {
    public static HeatParameters from(Map<String, Object> parameters) {
        try {
            var value = new HeatParameters(LocalDate.parse((String) parameters.get("startDate")),
                    LocalDate.parse((String) parameters.get("endDate")),
                    number(parameters, "temperaturePercentile", 90),
                    number(parameters, "vegetationPercentile", 25),
                    number(parameters, "maximumUncertaintyK", 3),
                    (int) number(parameters, "maximumTemporalOffsetDays", 5));
            value.validate();
            return value;
        } catch (RuntimeException error) {
            throw new IllegalArgumentException("Invalid Heat analysis parameters", error);
        }
    }

    public void validate() {
        if (startDate == null || endDate == null || endDate.isBefore(startDate)
                || ChronoUnit.DAYS.between(startDate, endDate) > 370)
            throw new IllegalArgumentException("Heat date range must be ordered and at most 371 days");
        if (!percentile(temperaturePercentile) || !percentile(vegetationPercentile)
                || !Double.isFinite(maximumUncertaintyK) || maximumUncertaintyK <= 0
                || maximumTemporalOffsetDays < 0 || maximumTemporalOffsetDays > 30)
            throw new IllegalArgumentException("Heat thresholds or temporal limits are outside supported bounds");
    }

    private static double number(Map<String, Object> values, String key, double fallback) {
        Object value = values.get(key);
        if (value == null) return fallback;
        if (!(value instanceof Number number)) throw new IllegalArgumentException(key + " must be numeric");
        return number.doubleValue();
    }

    private static boolean percentile(double value) { return Double.isFinite(value) && value > 0 && value < 100; }
}
