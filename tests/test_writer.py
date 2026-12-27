import subprocess

import numpy as np
import pytest
import zarr

from sleeplab_format import reader, writer
from pathlib import Path


@pytest.mark.parametrize('chunk_size, expected_chunks', [
    (None, None),
    (128, (32,)),
    (1, (1,)),
])
def test_zarr_sample_arrays(subjects, tmp_path, chunk_size, expected_chunks):
    subject = next(iter(subjects.values()))
    # Keep the one-sample chunk case small.
    for sample_array in subject.sample_arrays.values():
        sample_array.values_func = lambda: np.arange(64, dtype=np.float32)

    writer.write_sample_arrays(
        subject, tmp_path, format='zarr', zarr_chunksize=chunk_size,
        zarr_compression_level=3)

    restored = reader.read_sample_arrays(tmp_path)
    for name, original in subject.sample_arrays.items():
        values = original.values_func()
        saved = zarr.open_array(tmp_path / name / 'data.zarr', mode='r')
        if expected_chunks is not None:
            assert saved.chunks == expected_chunks
        assert saved.compressor.codec_id == 'zstd'
        assert saved.compressor.level == 3
        assert restored[name].values.dtype == values.dtype
        np.testing.assert_array_equal(restored[name].values, values)


@pytest.mark.parametrize('chunk_size', [0, -1])
def test_invalid_zarr_chunk_size(subjects, tmp_path, chunk_size):
    with pytest.raises(ValueError, match='zarr_chunksize'):
        writer.write_sample_arrays(
            next(iter(subjects.values())), tmp_path, format='zarr',
            zarr_chunksize=chunk_size)
    assert not any(tmp_path.iterdir())


def test_write_dataset(dataset, tmp_path):
    ds_dir = tmp_path / 'datasets'
    writer.write_dataset(dataset, ds_dir)

    # Assert that the created dataset is equal to tests/datasets
    tests_ds_dir = Path(__file__).parent / 'datasets'
    p = subprocess.run(['diff', '-r',
        str(ds_dir.resolve()), str(tests_ds_dir.resolve())])
    assert p.returncode == 0


def test_overwrite_existing_dataset(dataset, tmp_path):
    ds_dir = tmp_path / 'datasets'
    writer.write_dataset(dataset, ds_dir)

    # Assert that the created dataset is equal to tests/datasets
    tests_ds_dir = Path(__file__).parent / 'datasets'
    p = subprocess.run(['diff', '-r',
        str(ds_dir.resolve()), str(tests_ds_dir.resolve())])
    assert p.returncode == 0

    # Write again and assert
    writer.write_dataset(dataset, ds_dir)

    p = subprocess.run(['diff', '-r',
        str(ds_dir.resolve()), str(tests_ds_dir.resolve())])
    assert p.returncode == 0
