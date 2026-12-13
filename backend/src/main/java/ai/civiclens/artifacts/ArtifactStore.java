package ai.civiclens.artifacts;
import java.io.InputStream;
public interface ArtifactStore {
 ArtifactMetadata put(String scope,String domain,String fileName,String mediaType,InputStream input,long maxBytes) throws Exception;
 InputStream get(String storageKey) throws Exception;
 record ArtifactMetadata(String storageKey,String sha256,long byteSize,String mediaType){}
}
