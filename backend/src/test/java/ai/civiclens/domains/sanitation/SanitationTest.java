package ai.civiclens.domains.sanitation;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;
import org.springframework.web.server.ResponseStatusException;
import java.util.List;
import java.awt.image.BufferedImage;
import java.io.ByteArrayOutputStream;
import javax.imageio.ImageIO;
import static org.junit.jupiter.api.Assertions.*;

class SanitationTest {
 @Test void validatesReviewBoxesAndPriority() {
  var box=new SanitationController.Box(.1,.2,.4,.3);
  var candidate=new SanitationController.Candidate("OVERFLOWING_BIN",box,.8,"HIGH");
  assertDoesNotThrow(()->SanitationController.validateReview(new SanitationController.ReviewRequest("CANDIDATE",List.of(candidate),0,"Visible bin")));
  var invalid=new SanitationController.Candidate("WASTE_ACCUMULATION",new SanitationController.Box(.8,0,.4,.2),null,"HIGH");
  assertThrows(ResponseStatusException.class,()->SanitationController.validateReview(new SanitationController.ReviewRequest("CANDIDATE",List.of(invalid),0,"test")));
  assertThrows(ResponseStatusException.class,()->SanitationController.validateReview(new SanitationController.ReviewRequest("NO_VISIBLE_WASTE",List.of(candidate),0,"test")));
 }
 @Test void sanitizesImagesAndRejectsCorruption() throws Exception {
  assertThrows(ResponseStatusException.class,()->SanitationController.sanitize(new byte[]{1,2}));
  var data=new ByteArrayOutputStream();ImageIO.write(new BufferedImage(64,64,BufferedImage.TYPE_INT_RGB),"png",data);
  assertTrue(SanitationController.sanitize(data.toByteArray()).length>0);
 }
 @Test void validatesEmbeddingAndSignsJobScope() {
  var json=new ObjectMapper();var v=json.createArrayNode();for(int i=0;i<384;i++)v.add(i==0?1:0);
  assertEquals(1,SanitationResultPersistence.cosine(v,v),1e-9);
  assertThrows(IllegalArgumentException.class,()->SanitationResultPersistence.validateVector(json.createArrayNode()));
  assertNotEquals(SanitationController.sign("test","job1","run","UPLOAD","sha"),SanitationController.sign("test","job2","run","UPLOAD","sha"));
 }
}
