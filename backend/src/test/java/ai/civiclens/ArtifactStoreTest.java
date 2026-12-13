package ai.civiclens;

import ai.civiclens.artifacts.LocalArtifactStore;
import org.junit.jupiter.api.Test;
import java.io.ByteArrayInputStream;import java.nio.file.Files;import static org.junit.jupiter.api.Assertions.*;

class ArtifactStoreTest {
 @Test void writesChecksumsAndRejectsTraversalAndOversize() throws Exception {
  var store=new LocalArtifactStore(Files.createTempDirectory("artifact-test").toString());
  var artifact=store.put("tenant-1","water","result.tif","image/tiff",new ByteArrayInputStream("raster".getBytes()),100);
  assertEquals(6,artifact.byteSize());assertEquals(64,artifact.sha256().length());
  assertEquals("raster",new String(store.get(artifact.storageKey()).readAllBytes()));
  assertThrows(IllegalArgumentException.class,()->store.put("tenant","water","../secret","text/plain",new ByteArrayInputStream(new byte[10]),2));
  assertThrows(SecurityException.class,()->store.get("../../etc/passwd"));
 }
}
