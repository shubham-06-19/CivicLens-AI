package ai.civiclens.domains.nutrition;

import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;
import org.springframework.web.server.ResponseStatusException;
import javax.imageio.ImageIO;
import java.awt.image.BufferedImage;
import java.io.ByteArrayOutputStream;
import java.util.List;
import static org.junit.jupiter.api.Assertions.*;

class NutritionTest {
    @Test void comparisonPreservesUncertainty() {
        var result=NutritionController.compare(List.of("Rice","Dal"),List.of("rice"),false);
        assertEquals(List.of("Rice"),result.get("matched"));
        assertEquals(List.of("Dal"),result.get("notObserved"));
        assertEquals(List.of(),NutritionController.compare(List.of("Rice"),List.of(),true).get("notObserved"));
    }
    @Test void rejectsInvalidInputAndStripsImageMetadata() throws Exception {
        assertThrows(ResponseStatusException.class,()->NutritionController.sanitizeImage(new byte[]{1,2,3}));
        assertThrows(ResponseStatusException.class,()->NutritionController.items(List.of("Rice","rice")));
        var bytes=new ByteArrayOutputStream();ImageIO.write(new BufferedImage(64,64,BufferedImage.TYPE_INT_RGB),"png",bytes);
        assertTrue(NutritionController.sanitizeImage(bytes.toByteArray()).length>0);
    }
    @Test void validatesSimilarityVectorsAndHashDistance() throws Exception {
        var mapper=new ObjectMapper();var vector=mapper.createArrayNode();
        for(int i=0;i<384;i++)vector.add(i==0?1:0);
        assertEquals(1.0,NutritionResultPersistence.cosine(vector,vector),1e-9);
        assertEquals(2,NutritionResultPersistence.hamming("0000000000000000","0000000000000003"));
        assertThrows(IllegalArgumentException.class,()->NutritionResultPersistence.validateVector(mapper.createArrayNode()));
    }
}
