package ai.civiclens.domains.roads;

import org.junit.jupiter.api.Test;
import java.time.LocalDate;
import java.util.List;
import java.util.UUID;
import static org.junit.jupiter.api.Assertions.*;

class RoadsAnalysisControllerTest {
    @Test void validatesBoundedRequests() {
        var today=LocalDate.of(2026,12,15);
        var id=UUID.randomUUID();
        assertDoesNotThrow(()->RoadsAnalysisController.validate(new RoadsAnalysisController.Request(id,
                today.minusDays(20),today,"CACHE",20),today));
        assertThrows(IllegalArgumentException.class,()->RoadsAnalysisController.validate(new RoadsAnalysisController.Request(id,
                today,today.plusDays(1),"LIVE",20),today));
        assertThrows(IllegalArgumentException.class,()->RoadsAnalysisController.validate(new RoadsAnalysisController.Request(id,
                today,today,"CACHE",26),today));
    }
    @Test void acceptsOnlyExplicitReviewedCandidatesWithNormalizedBoxes() {
        var box=new RoadsAnalysisController.Box(.1,.2,.3,.4);
        var candidate=new RoadsAnalysisController.Candidate("CRACKING",box,.8);
        assertDoesNotThrow(()->RoadsAnalysisController.validateReview(new RoadsAnalysisController.ReviewRequest("CANDIDATE",List.of(candidate),0)));
        assertDoesNotThrow(()->RoadsAnalysisController.validateReview(new RoadsAnalysisController.ReviewRequest("NOT_ROAD_SCENE",List.of(),0)));
        assertThrows(IllegalArgumentException.class,()->RoadsAnalysisController.validateReview(new RoadsAnalysisController.ReviewRequest("CANDIDATE",List.of(),0)));
        var invalid=new RoadsAnalysisController.Candidate("POTHOLE",new RoadsAnalysisController.Box(.9,0,.2,.1),null);
        assertThrows(IllegalArgumentException.class,()->RoadsAnalysisController.validateReview(new RoadsAnalysisController.ReviewRequest("CANDIDATE",List.of(invalid),0)));
        assertThrows(IllegalArgumentException.class,()->RoadsAnalysisController.validateReview(new RoadsAnalysisController.ReviewRequest("NO_VISIBLE_DEFECT",List.of(candidate),0)));
    }
}
