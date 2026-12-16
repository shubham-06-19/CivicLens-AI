package ai.civiclens.intelligence;

import java.net.http.HttpResponse;
import java.nio.ByteBuffer;
import java.util.List;
import java.util.concurrent.CompletionStage;
import java.util.concurrent.Flow;

/** Reject oversized local HTTP responses while streaming, before buffering them. */
final class LimitedResponseBody implements HttpResponse.BodySubscriber<byte[]> {
    private final HttpResponse.BodySubscriber<byte[]> delegate = HttpResponse.BodySubscribers.ofByteArray();
    private final int limit;
    private int received;
    private Flow.Subscription subscription;
    private boolean rejected;

    LimitedResponseBody(int limit) { this.limit = limit; }

    public CompletionStage<byte[]> getBody() { return delegate.getBody(); }
    public void onSubscribe(Flow.Subscription subscription) {
        this.subscription = subscription;
        delegate.onSubscribe(subscription);
    }
    public void onNext(List<ByteBuffer> buffers) {
        if (rejected) return;
        long size = received;
        for (var buffer : buffers) size += buffer.remaining();
        if (size > limit) {
            rejected = true;
            subscription.cancel();
            delegate.onError(new IllegalStateException("Local response exceeds size limit"));
            return;
        }
        received = (int) size;
        delegate.onNext(buffers);
    }
    public void onError(Throwable error) { if (!rejected) delegate.onError(error); }
    public void onComplete() { if (!rejected) delegate.onComplete(); }
}
