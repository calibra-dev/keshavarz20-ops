#!/usr/bin/env python3

import k21_parallel_batch_refresh as runner
import k21_shared_media_patch as shared_media_patch

shared_media_diag = shared_media_patch.install_patch(runner.b)

if __name__ == '__main__':
    print('Shared-media guard:', shared_media_diag, flush=True)
    runner.main()
