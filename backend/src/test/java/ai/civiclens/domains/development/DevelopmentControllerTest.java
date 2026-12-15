package ai.civiclens.domains.development;

import org.junit.jupiter.api.Test;
import java.time.LocalDate;
import java.util.UUID;
import static org.junit.jupiter.api.Assertions.*;

class DevelopmentControllerTest {
    private final LocalDate today=LocalDate.of(2026,12,16);
    private final UUID project=UUID.randomUUID();
    @Test void photoValidationRejectsCorruptionAndNormalizesImages() throws Exception {
        assertThrows(IllegalArgumentException.class,()->DevelopmentController.sanitizePhoto(new byte[]{1,2,3}));
        var image=new java.awt.image.BufferedImage(48,48,java.awt.image.BufferedImage.TYPE_INT_RGB);
        var bytes=new java.io.ByteArrayOutputStream();
        javax.imageio.ImageIO.write(image,"png",bytes);
        var normalized=DevelopmentController.sanitizePhoto(bytes.toByteArray());
        assertEquals(48,javax.imageio.ImageIO.read(new java.io.ByteArrayInputStream(normalized)).getWidth());
        assertEquals((byte)0xff,normalized[0]);
    }
    @Test void validatesOrderedDatesAndFiniteThresholds(){
        var start=LocalDate.of(2025,3,12);var end=start.plusDays(10);
        assertDoesNotThrow(()->DevelopmentController.validate(new DevelopmentController.AnalysisRequest(project,null,start,end,.1,20d,null),today));
        assertThrows(IllegalArgumentException.class,()->DevelopmentController.validate(
            new DevelopmentController.AnalysisRequest(project,null,end,start,.1,20d,null),today));
        assertThrows(IllegalArgumentException.class,()->DevelopmentController.validate(
            new DevelopmentController.AnalysisRequest(project,null,start,end,Double.NaN,20d,null),today));
        assertThrows(IllegalArgumentException.class,()->DevelopmentController.validate(
            new DevelopmentController.AnalysisRequest(project,null,start,today.plusDays(1),.1,20d,null),today));
    }
}
