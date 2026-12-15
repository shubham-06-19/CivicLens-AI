package ai.civiclens.domains.education;

import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;
import org.springframework.web.server.ResponseStatusException;
import javax.imageio.ImageIO;
import java.awt.image.BufferedImage;
import java.io.ByteArrayOutputStream;
import java.util.List;
import static org.junit.jupiter.api.Assertions.*;

class EducationTest {
    @Test void sanitizesOnlyBoundedReadableImages() throws Exception {
        assertThrows(ResponseStatusException.class,()->EducationController.sanitize(new byte[]{1,2,3}));
        var bytes=new ByteArrayOutputStream();
        ImageIO.write(new BufferedImage(64,64,BufferedImage.TYPE_INT_RGB),"png",bytes);
        byte[] clean=EducationController.sanitize(bytes.toByteArray());
        assertNotEquals(bytes.toByteArray().length,clean.length);
        assertEquals(64,ImageIO.read(new java.io.ByteArrayInputStream(clean)).getWidth());
    }
    @Test void validatesAnnotationsAndRejectsNonFiniteBoxes(){
        var valid=new EducationController.Candidate("CRACK",new EducationController.Box(.1,.2,.3,.4));
        assertDoesNotThrow(()->EducationController.validateReview(new EducationController.ReviewRequest(
                "CANDIDATE",List.of(valid),"UNASSESSED","Visible line",0)));
        var invalid=new EducationController.Candidate("CRACK",new EducationController.Box(Double.NaN,0,1,1));
        assertThrows(ResponseStatusException.class,()->EducationController.validateReview(new EducationController.ReviewRequest(
                "CANDIDATE",List.of(invalid),"UNASSESSED","Visible line",0)));
        assertThrows(ResponseStatusException.class,()->EducationController.validateReview(new EducationController.ReviewRequest(
                "NO_VISIBLE_DEFECT",List.of(valid),"AGREES","Review",0)));
    }
    @Test void sourceUrlsDoNotAcceptCredentialsOrTokens(){
        assertEquals("https://example.org/photo",EducationController.sourceUrl("https://example.org/photo"));
        assertThrows(ResponseStatusException.class,()->EducationController.sourceUrl("https://example.org/photo?token=x"));
        assertThrows(ResponseStatusException.class,()->EducationController.sourceUrl("https://user@example.org/photo"));
    }
    @Test void cosineRequiresFiniteNormalizedSizeVectors(){
        var json=new ObjectMapper();var a=json.createArrayNode();
        for(int i=0;i<384;i++)a.add(i==0?1:0);
        assertEquals(1,EducationController.cosine(a,a),1e-9);
        assertNull(EducationController.cosine(a,json.createArrayNode()));
    }
}
