"""
Validation Script for LLM Reconstruction vs. Ground Truth
Compares LLM predictions against manual ground truth (146 studies)
Computes: accuracy, precision, recall, F1, MAE, MRE per study and overall
"""

import pandas as pd
import numpy as np
import re
from typing import Dict, List, Tuple, Optional, Set
import json
from pathlib import Path

class LLMValidator:
    """Validates LLM reconstruction results against ground truth."""
    
    def __init__(self, ground_truth_path: str, llm_predictions_path: str = None):
        """
        Initialize validator.
        
        Args:
            ground_truth_path: Path to Excel file with ground truth (Validation_score.xlsx)
            llm_predictions_path: Path to LLM predictions (CSV/JSON/Excel). If None, will be provided per study.
        """
        self.ground_truth_path = ground_truth_path
        self.llm_predictions_path = llm_predictions_path
        
        # Load ground truth
        print(f"Loading ground truth from: {ground_truth_path}")
        self.ground_truth_df = pd.read_excel(ground_truth_path)
        
        # Get unique study references: try common column names, then first column
        ref_col = None
        for col in ['reference', 'Reference', 'REFERENCE', 'study_id', 'Study_ID', 'Study ID', 'Study', 'Ref', 'ID', 'Index']:
            if col in self.ground_truth_df.columns:
                ref_col = col
                break
        
        if ref_col is None:
            ref_col = self.ground_truth_df.columns[0]
            print(f"Warning: No 'reference' column found. Using first column: {ref_col}")
        
        self.reference_column = ref_col
        # Build list of unique study IDs (numeric where possible for 1-146)
        raw_ids = self.ground_truth_df[ref_col].dropna().unique()
        self.study_ids = sorted(set(n for x in raw_ids for n in [self._normalize_study_id(x)] if n is not None))
        print(f"Found {len(self.study_ids)} unique studies: {self.study_ids[:5]}...")
        
        # Tolerance definitions for numeric fields
        self.tolerances = {
            'migration_coefficient': {'type': 'relative', 'value': 0.01},  # ±1%
            'w_b_ratio': {'type': 'absolute', 'value': 0.01},  # ±0.01
            'water': {'type': 'relative', 'value': 0.01},  # ±1%
            'cement': {'type': 'relative', 'value': 0.01},  # ±1%
            'fly_ash': {'type': 'relative', 'value': 0.01},
            'slag': {'type': 'relative', 'value': 0.01},
            'silica_fume': {'type': 'relative', 'value': 0.01},
            'aggregates': {'type': 'relative', 'value': 0.01},
            'curing_age': {'type': 'absolute', 'value': 1},  # ±1 day
            'test_temperature': {'type': 'absolute', 'value': 1},  # ±1°C
        }
        
        # Results storage
        self.results = {
            'study_level': [],
            'column_level': {},
            'overall': {}
        }
    
    def _normalize_study_id(self, val) -> Optional[int]:
        """Convert various study ID formats to int (1-146). Accepts 1, '1', '[1]', 'Study 1', etc."""
        if pd.isna(val):
            return None
        s = str(val).strip()
        # Remove brackets: [1] -> 1
        if s.startswith('[') and s.endswith(']'):
            s = s[1:-1].strip()
        # Remove "Study " prefix
        if s.lower().startswith('study'):
            s = s[5:].strip()
        try:
            n = int(float(s))
            return n if 1 <= n <= 200 else None  # allow up to 200 for flexibility
        except (ValueError, TypeError):
            return None
    
    def _study_id_matches(self, ref_val, study_id: int) -> bool:
        """True if ref_val (from ground truth) corresponds to this study_id."""
        if ref_val == study_id:
            return True
        normalized = self._normalize_study_id(ref_val)
        return normalized == study_id
    
    def _normalize_column_name(self, name: str) -> str:
        """Normalize column name for matching (e.g. 'Water content (kg/m3)' <-> 'Water_Content_kg_m3')."""
        if not name or (isinstance(name, float) and pd.isna(name)):
            return ""
        s = str(name).strip().lower()
        # Replace spaces, parentheses, slashes, hyphens with underscore
        s = re.sub(r"[\s\-/()\[\]]+", "_", s)
        s = re.sub(r"_+", "_", s).strip("_")
        return s
    
    def _align_columns(
        self,
        gt_data: pd.DataFrame,
        llm_data: pd.DataFrame,
    ) -> Tuple[List[Tuple[str, str]], List[str], List[str]]:
        """
        Align columns by normalized name so GT and LLM columns that refer to the same
        quantity are compared. Returns (column_pairs, gt_only_cols, llm_only_cols).
        """
        gt_cols = [c for c in gt_data.columns if c != self.reference_column]
        llm_cols = [c for c in llm_data.columns if c != self.reference_column]
        norm_to_gt = {}
        for c in gt_cols:
            n = self._normalize_column_name(c)
            if n and n not in norm_to_gt:
                norm_to_gt[n] = c
        norm_to_llm = {}
        for c in llm_cols:
            n = self._normalize_column_name(c)
            if n and n not in norm_to_llm:
                norm_to_llm[n] = c
        common_norms = set(norm_to_gt) & set(norm_to_llm)
        column_pairs = [(norm_to_gt[n], norm_to_llm[n]) for n in common_norms]
        gt_only = [norm_to_gt[n] for n in set(norm_to_gt) - set(norm_to_llm)]
        llm_only = [norm_to_llm[n] for n in set(norm_to_llm) - set(norm_to_gt)]
        return column_pairs, gt_only, llm_only
    
    def validate_study(self, study_id: int, llm_data: pd.DataFrame) -> Dict:
        """
        Validate one study.
        
        Args:
            study_id: Study reference number (1-146)
            llm_data: DataFrame with LLM predictions for this study
        
        Returns:
            Dictionary with validation results
        """
        # Get ground truth for this study (accept 1, "1", "[1]", "Study 1", etc.)
        ref_vals = self.ground_truth_df[self.reference_column]
        try:
            mask = ref_vals.apply(lambda v: self._study_id_matches(v, study_id))
            gt_study = self.ground_truth_df[mask].copy()
        except Exception:
            gt_study = self.ground_truth_df[
                (ref_vals == study_id) |
                (ref_vals.astype(str).str.strip() == str(study_id))
            ].copy()
        
        # If still no rows, try every column to find one that contains this study_id
        if len(gt_study) == 0:
            for col in self.ground_truth_df.columns:
                if col == self.reference_column:
                    continue
                try:
                    mask = self.ground_truth_df[col].apply(lambda v: self._study_id_matches(v, study_id))
                    candidate = self.ground_truth_df[mask]
                    if len(candidate) > 0:
                        gt_study = candidate.copy()
                        self.reference_column = col
                        break
                except Exception:
                    continue
        
        if len(gt_study) == 0:
            return {
                'study_id': study_id,
                'expected_rows': 0,
                'reconstructed_rows': len(llm_data),
                'row_count_match': False,
                'error': f'Study {study_id} not found in ground truth. Tried column "{self.reference_column}" with values 1, "1", "[1]", "Study 1". Check your Excel column for study ID.',
                'row_level_results': [],
                'column_level_results': {},
                'study_accuracy': 0.0,
                'study_precision': 0.0,
                'study_recall': 0.0,
                'study_f1': 0.0,
                'total_cells': 0,
                'correct_cells': 0,
                'mismatch_cells': 0,
                'missing_cells': 0,
                'hallucination_cells': 0
            }
        
        # Step 1: Row-count validation
        expected_rows = len(gt_study)
        reconstructed_rows = len(llm_data)
        row_count_match = expected_rows == reconstructed_rows
        
        study_result = {
            'study_id': study_id,
            'expected_rows': expected_rows,
            'reconstructed_rows': reconstructed_rows,
            'row_count_match': row_count_match,
            'row_level_results': [],
            'column_level_results': {},
            'study_accuracy': 0.0,
            'study_precision': 0.0,
            'study_recall': 0.0,
            'study_f1': 0.0,
            'total_cells': 0,
            'correct_cells': 0,
            'mismatch_cells': 0,
            'missing_cells': 0,
            'hallucination_cells': 0
        }
        
        # Step 2: If row count matches, do row-by-row comparison
        if row_count_match:
            # Match rows (try by mix_id + age + temperature, or by position)
            row_matches = self._match_rows(gt_study, llm_data)
            # Align columns by normalized name so "Water content (kg/m3)" matches "Water_Content_kg_m3"
            column_pairs, gt_only_cols, llm_only_cols = self._align_columns(gt_study, llm_data)
            
            # Compare each matched row using aligned columns
            for gt_idx, llm_idx in row_matches:
                row_result = self._compare_row(
                    gt_study.iloc[gt_idx],
                    llm_data.iloc[llm_idx],
                    study_id,
                    column_pairs,
                    gt_only_cols,
                    llm_only_cols,
                )
                study_result['row_level_results'].append(row_result)
                study_result['total_cells'] += row_result['total_fields']
                study_result['correct_cells'] += row_result['correct_fields']
                study_result['mismatch_cells'] += row_result['mismatch_fields']
                study_result['missing_cells'] += row_result['missing_fields']
                study_result['hallucination_cells'] += row_result['hallucination_fields']
            
            # Compute study-level metrics
            # IMPORTANT: Study-level metrics are computed DIRECTLY from all cells,
            # NOT by averaging row-level or column-level metrics.
            # This is the scientifically correct approach for validation.
            # 
            # Methodology:
            # 1. Cell-level: Classify each cell (Match/Mismatch/Missing/Hallucination)
            # 2. Row-level: Compute row accuracy (for insights, NOT aggregation)
            # 3. Column-level: Compute precision/recall/F1 per field (for insights, NOT aggregation)
            # 4. Study-level: Compute metrics directly from all cells (PRIMARY METRIC)
            #
            # Study Accuracy = (Total correct cells / Total cells) × 100%
            # Study Precision = (Correct / (Correct + Mismatch + Hallucination)) × 100%
            # Study Recall = (Correct / (Correct + Mismatch + Missing)) × 100%
            # Study F1 = Harmonic mean of Precision and Recall
            
            if study_result['total_cells'] > 0:
                study_result['study_accuracy'] = (
                    study_result['correct_cells'] / study_result['total_cells']
                ) * 100
                
                # Precision = correct / (correct + mismatch + hallucination)
                total_reconstructed = (
                    study_result['correct_cells'] +
                    study_result['mismatch_cells'] +
                    study_result['hallucination_cells']
                )
                if total_reconstructed > 0:
                    study_result['study_precision'] = (
                        study_result['correct_cells'] / total_reconstructed
                    ) * 100
                
                # Recall = correct / (correct + mismatch + missing)
                total_ground_truth = (
                    study_result['correct_cells'] +
                    study_result['mismatch_cells'] +
                    study_result['missing_cells']
                )
                if total_ground_truth > 0:
                    study_result['study_recall'] = (
                        study_result['correct_cells'] / total_ground_truth
                    ) * 100
                
                # F1 score (harmonic mean)
                if (study_result['study_precision'] + study_result['study_recall']) > 0:
                    study_result['study_f1'] = (
                        2 * study_result['study_precision'] * study_result['study_recall'] /
                        (study_result['study_precision'] + study_result['study_recall'])
                    )
            
            # Step 3: Column-level metrics for this study (using same column alignment)
            study_result['column_level_results'] = self._compute_column_metrics(
                gt_study, llm_data, row_matches, column_pairs, gt_only_cols, llm_only_cols
            )
        else:
            study_result['error'] = (
                f"Row count mismatch: expected {expected_rows}, got {reconstructed_rows}"
            )
        
        return study_result
    
    def _match_rows(self, gt_data: pd.DataFrame, llm_data: pd.DataFrame) -> List[Tuple[int, int]]:
        """
        Match rows between ground truth and LLM data.
        Tries: mix_id + age + temperature, then falls back to position matching.
        
        Returns:
            List of (gt_index, llm_index) tuples
        """
        matches = []
        
        # Try to match by unique identifiers
        id_cols = []
        for col in ['mix_id', 'Mix_ID', 'mix_ID', 'curing_age', 'Curing_Age', 'test_temperature', 'Test_Temperature']:
            if col in gt_data.columns and col in llm_data.columns:
                id_cols.append(col)
        
        if len(id_cols) > 0:
            # Match by identifiers
            for gt_idx, gt_row in gt_data.iterrows():
                best_match = None
                best_score = 0
                
                for llm_idx, llm_row in llm_data.iterrows():
                    score = sum(
                        1 for col in id_cols
                        if self._values_match(gt_row[col], llm_row[col], col)
                    )
                    if score > best_score:
                        best_score = score
                        best_match = llm_idx
                
                if best_match is not None and best_match not in [m[1] for m in matches]:
                    matches.append((gt_idx, best_match))
        else:
            # Fall back to position matching (row 1 -> row 1, etc.)
            min_len = min(len(gt_data), len(llm_data))
            matches = [(i, i) for i in range(min_len)]
        
        return matches
    
    def _compare_row(
        self,
        gt_row: pd.Series,
        llm_row: pd.Series,
        study_id: int,
        column_pairs: List[Tuple[str, str]],
        gt_only_cols: List[str],
        llm_only_cols: List[str],
    ) -> Dict:
        """
        Compare one row field-by-field using aligned columns (same logical field
        even if GT and LLM use different column names).
        
        Returns:
            Dictionary with comparison results
        """
        row_result = {
            'study_id': study_id,
            'total_fields': 0,
            'correct_fields': 0,
            'mismatch_fields': 0,
            'missing_fields': 0,
            'hallucination_fields': 0,
            'field_results': {}
        }
        
        # Aligned columns: compare gt_col value vs llm_col value
        for gt_col, llm_col in column_pairs:
            gt_value = gt_row.get(gt_col)
            llm_value = llm_row.get(llm_col)
            # Skip if both are NaN (no impact on precision/recall)
            if pd.isna(gt_value) and pd.isna(llm_value):
                continue
            row_result['total_fields'] += 1
            match_status = self._check_match(llm_value, gt_value, gt_col)
            field_key = gt_col  # use GT name as canonical for reporting
            row_result['field_results'][field_key] = {
                'llm_value': llm_value,
                'gt_value': gt_value,
                'match': match_status['match'],
                'error_type': match_status['error_type'],
                'absolute_error': match_status.get('absolute_error', 0),
                'relative_error': match_status.get('relative_error', 0),
            }
            if match_status['match']:
                row_result['correct_fields'] += 1
            elif match_status['error_type'] == 'mismatch':
                row_result['mismatch_fields'] += 1
            elif match_status['error_type'] == 'missing':
                row_result['missing_fields'] += 1
            elif match_status['error_type'] == 'hallucination':
                row_result['hallucination_fields'] += 1
        
        # GT-only columns: ground truth has value, LLM did not extract -> missing
        for gt_col in gt_only_cols:
            gt_value = gt_row.get(gt_col)
            if pd.isna(gt_value):
                continue
            row_result['total_fields'] += 1
            row_result['missing_fields'] += 1
            row_result['field_results'][gt_col] = {
                'llm_value': None,
                'gt_value': gt_value,
                'match': False,
                'error_type': 'missing',
                'absolute_error': 0,
                'relative_error': 0,
            }
        
        # LLM-only columns: LLM extracted value not in GT -> hallucination
        for llm_col in llm_only_cols:
            llm_value = llm_row.get(llm_col)
            if pd.isna(llm_value):
                continue
            row_result['total_fields'] += 1
            row_result['hallucination_fields'] += 1
            row_result['field_results'][llm_col] = {
                'llm_value': llm_value,
                'gt_value': None,
                'match': False,
                'error_type': 'hallucination',
                'absolute_error': 0,
                'relative_error': 0,
            }
        
        row_result['row_accuracy'] = (
            (row_result['correct_fields'] / row_result['total_fields']) * 100
            if row_result['total_fields'] > 0 else 0.0
        )
        
        return row_result
    
    def _check_match(self, llm_value, gt_value, field_name: str) -> Dict:
        """
        Check if values match within tolerance.
        
        Returns:
            Dictionary with match status and error info
        """
        result = {
            'match': False,
            'error_type': None,
            'absolute_error': None,
            'relative_error': None
        }
        
        # Handle missing values
        llm_is_na = pd.isna(llm_value) or (isinstance(llm_value, str) and llm_value.lower() in ['missing', 'null', ''])
        gt_is_na = pd.isna(gt_value) or (isinstance(gt_value, str) and gt_value.lower() in ['missing', 'null', ''])
        
        if llm_is_na and gt_is_na:
            result['match'] = True
            result['error_type'] = 'both_missing'
            return result
        elif llm_is_na and not gt_is_na:
            result['error_type'] = 'missing'
            return result
        elif not llm_is_na and gt_is_na:
            result['error_type'] = 'hallucination'
            return result
        
        # Both have values - check match
        # Check if numeric
        try:
            llm_num = float(llm_value)
            gt_num = float(gt_value)
            
            # Get tolerance for this field
            tolerance = self.tolerances.get(field_name.lower(), {'type': 'exact'})
            
            if tolerance['type'] == 'exact':
                result['match'] = (llm_num == gt_num)
            elif tolerance['type'] == 'absolute':
                diff = abs(llm_num - gt_num)
                result['match'] = (diff <= tolerance['value'])
                result['absolute_error'] = diff
            elif tolerance['type'] == 'relative':
                if gt_num == 0:
                    result['match'] = (llm_num == 0)
                else:
                    rel_error = abs(llm_num - gt_num) / abs(gt_num)
                    result['match'] = (rel_error <= tolerance['value'])
                    result['relative_error'] = rel_error * 100
                    result['absolute_error'] = abs(llm_num - gt_num)
            
            if not result['match']:
                result['error_type'] = 'mismatch'
            
        except (ValueError, TypeError):
            # Text comparison
            llm_str = str(llm_value).strip().lower()
            gt_str = str(gt_value).strip().lower()
            result['match'] = (llm_str == gt_str)
            
            if not result['match']:
                result['error_type'] = 'mismatch'
        
        return result
    
    def _values_match(self, val1, val2, field_name: str = None) -> bool:
        """Quick check if two values match (for row matching)."""
        if pd.isna(val1) and pd.isna(val2):
            return True
        if pd.isna(val1) or pd.isna(val2):
            return False
        
        try:
            return float(val1) == float(val2)
        except (ValueError, TypeError):
            return str(val1).strip().lower() == str(val2).strip().lower()
    
    def _compute_column_metrics(
        self,
        gt_data: pd.DataFrame,
        llm_data: pd.DataFrame,
        row_matches: List[Tuple[int, int]],
        column_pairs: List[Tuple[str, str]],
        gt_only_cols: List[str],
        llm_only_cols: List[str],
    ) -> Dict:
        """Compute precision/recall/F1 per aligned column (same logical field as row comparison)."""
        column_metrics = {}
        
        for gt_col, llm_col in column_pairs:
            matches = 0
            mismatches = 0
            missing = 0
            hallucinations = 0
            errors = []
            for gt_idx, llm_idx in row_matches:
                gt_val = gt_data.iloc[gt_idx].get(gt_col)
                llm_val = llm_data.iloc[llm_idx].get(llm_col)
                if pd.isna(gt_val) and pd.isna(llm_val):
                    continue  # skip both-NaN so column metrics align with overall
                match_status = self._check_match(llm_val, gt_val, gt_col)
                if match_status['match']:
                    matches += 1
                elif match_status['error_type'] == 'mismatch':
                    mismatches += 1
                    if match_status.get('absolute_error') is not None:
                        errors.append(match_status['absolute_error'])
                elif match_status['error_type'] == 'missing':
                    missing += 1
                elif match_status['error_type'] == 'hallucination':
                    hallucinations += 1
            total_reconstructed = matches + mismatches + hallucinations
            total_ground_truth = matches + mismatches + missing
            precision = (matches / total_reconstructed * 100) if total_reconstructed > 0 else 0.0
            recall = (matches / total_ground_truth * 100) if total_ground_truth > 0 else 0.0
            f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
            column_metrics[gt_col] = {
                'matches': matches,
                'mismatches': mismatches,
                'missing': missing,
                'hallucinations': hallucinations,
                'precision': precision,
                'recall': recall,
                'f1': f1,
                'mae': np.mean(errors) if errors else None,
                'mre': None,
            }
        
        # GT-only and LLM-only columns (for completeness; recall=0 or precision=0)
        for gt_col in gt_only_cols:
            column_metrics[gt_col] = {
                'matches': 0, 'mismatches': 0, 'missing': 0, 'hallucinations': 0,
                'precision': 0.0, 'recall': 0.0, 'f1': 0.0, 'mae': None, 'mre': None,
            }
        for llm_col in llm_only_cols:
            column_metrics[llm_col] = {
                'matches': 0, 'mismatches': 0, 'missing': 0, 'hallucinations': 0,
                'precision': 0.0, 'recall': 0.0, 'f1': 0.0, 'mae': None, 'mre': None,
            }
        
        return column_metrics
    
    def validate_all_studies(self, llm_predictions_dict: Dict[int, pd.DataFrame]) -> Dict:
        """
        Validate all studies.
        
        Args:
            llm_predictions_dict: Dictionary mapping study_id -> DataFrame with LLM predictions
        
        Returns:
            Complete validation results
        """
        print(f"\n{'='*60}")
        print("VALIDATING ALL STUDIES")
        print(f"{'='*60}\n")
        
        all_study_results = []
        all_column_metrics = {}
        
        for study_id in range(1, 147):  # Studies 1-146
            if study_id not in llm_predictions_dict:
                print(f"⚠️  Study {study_id}: No LLM predictions provided")
                continue
            
            print(f"Validating Study {study_id}...", end=" ")
            llm_data = llm_predictions_dict[study_id]
            
            study_result = self.validate_study(study_id, llm_data)
            all_study_results.append(study_result)
            
            # Print summary
            if study_result.get('row_count_match'):
                print(f"✓ Row count match | Accuracy: {study_result['study_accuracy']:.1f}% | "
                      f"Precision: {study_result['study_precision']:.1f}% | "
                      f"Recall: {study_result['study_recall']:.1f}% | "
                      f"F1: {study_result['study_f1']:.1f}%")
            else:
                print(f"✗ Row count mismatch: expected {study_result['expected_rows']}, "
                      f"got {study_result['reconstructed_rows']}")
            
            # Aggregate column-level metrics
            for field, metrics in study_result.get('column_level_results', {}).items():
                if field not in all_column_metrics:
                    all_column_metrics[field] = {
                        'matches': 0,
                        'mismatches': 0,
                        'missing': 0,
                        'hallucinations': 0,
                        'errors': []
                    }
                
                all_column_metrics[field]['matches'] += metrics['matches']
                all_column_metrics[field]['mismatches'] += metrics['mismatches']
                all_column_metrics[field]['missing'] += metrics['missing']
                all_column_metrics[field]['hallucinations'] += metrics['hallucinations']
                if metrics.get('mae'):
                    all_column_metrics[field]['errors'].append(metrics['mae'])
        
        # Compute overall column-level metrics
        overall_column_metrics = {}
        for field, counts in all_column_metrics.items():
            total_reconstructed = counts['matches'] + counts['mismatches'] + counts['hallucinations']
            total_ground_truth = counts['matches'] + counts['mismatches'] + counts['missing']
            
            precision = (counts['matches'] / total_reconstructed * 100) if total_reconstructed > 0 else 0.0
            recall = (counts['matches'] / total_ground_truth * 100) if total_ground_truth > 0 else 0.0
            f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
            mae = np.mean(counts['errors']) if counts['errors'] else None
            
            overall_column_metrics[field] = {
                'precision': precision,
                'recall': recall,
                'f1': f1,
                'mae': mae,
                'matches': counts['matches'],
                'mismatches': counts['mismatches'],
                'missing': counts['missing'],
                'hallucinations': counts['hallucinations']
            }
        
        # Compute overall metrics
        total_cells = sum(r.get('total_cells', 0) for r in all_study_results)
        correct_cells = sum(r.get('correct_cells', 0) for r in all_study_results)
        mismatch_cells = sum(r.get('mismatch_cells', 0) for r in all_study_results)
        missing_cells = sum(r.get('missing_cells', 0) for r in all_study_results)
        hallucination_cells = sum(r.get('hallucination_cells', 0) for r in all_study_results)
        
        overall_accuracy = (correct_cells / total_cells * 100) if total_cells > 0 else 0.0
        total_reconstructed = correct_cells + mismatch_cells + hallucination_cells
        overall_precision = (correct_cells / total_reconstructed * 100) if total_reconstructed > 0 else 0.0
        total_ground_truth = correct_cells + mismatch_cells + missing_cells
        overall_recall = (correct_cells / total_ground_truth * 100) if total_ground_truth > 0 else 0.0
        overall_f1 = (2 * overall_precision * overall_recall / (overall_precision + overall_recall)
                     if (overall_precision + overall_recall) > 0 else 0.0)
        
        row_count_matches = sum(1 for r in all_study_results if r.get('row_count_match', False))
        row_count_match_rate = (row_count_matches / len(all_study_results)) * 100 if all_study_results else 0.0
        
        results = {
            'study_level': all_study_results,
            'column_level': overall_column_metrics,
            'overall': {
                'total_studies': len(all_study_results),
                'row_count_match_rate': row_count_match_rate,
                'overall_accuracy': overall_accuracy,
                'overall_precision': overall_precision,
                'overall_recall': overall_recall,
                'overall_f1': overall_f1,
                'total_cells': total_cells,
                'correct_cells': correct_cells,
                'mismatch_cells': mismatch_cells,
                'missing_cells': missing_cells,
                'hallucination_cells': hallucination_cells
            }
        }
        
        self.results = results
        return results
    
    def save_results(self, output_path: str):
        """Save validation results to Excel file."""
        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
            # Study-level summary
            study_summary = []
            for r in self.results['study_level']:
                study_summary.append({
                    'Study_ID': r['study_id'],
                    'Expected_Rows': r['expected_rows'],
                    'Reconstructed_Rows': r['reconstructed_rows'],
                    'Row_Count_Match': r['row_count_match'],
                    'Study_Accuracy_%': r.get('study_accuracy', 0),
                    'Study_Precision_%': r.get('study_precision', 0),
                    'Study_Recall_%': r.get('study_recall', 0),
                    'Study_F1_%': r.get('study_f1', 0),
                    'Total_Cells': r.get('total_cells', 0),
                    'Correct_Cells': r.get('correct_cells', 0),
                    'Mismatch_Cells': r.get('mismatch_cells', 0),
                    'Missing_Cells': r.get('missing_cells', 0),
                    'Hallucination_Cells': r.get('hallucination_cells', 0)
                })
            
            pd.DataFrame(study_summary).to_excel(writer, sheet_name='Study_Summary', index=False)
            
            # Column-level metrics
            column_summary = []
            for field, metrics in self.results['column_level'].items():
                column_summary.append({
                    'Field': field,
                    'Precision_%': metrics['precision'],
                    'Recall_%': metrics['recall'],
                    'F1_%': metrics['f1'],
                    'MAE': metrics.get('mae', ''),
                    'Matches': metrics['matches'],
                    'Mismatches': metrics['mismatches'],
                    'Missing': metrics['missing'],
                    'Hallucinations': metrics['hallucinations']
                })
            
            pd.DataFrame(column_summary).to_excel(writer, sheet_name='Column_Metrics', index=False)
            
            # Overall summary
            overall_df = pd.DataFrame([self.results['overall']])
            overall_df.to_excel(writer, sheet_name='Overall_Summary', index=False)
        
        print(f"\n✓ Results saved to: {output_path}")


# ============================================================================
# USAGE EXAMPLE FOR GOOGLE COLAB
# ============================================================================

def main():
    """
    Main function for Google Colab usage.
    
    Usage:
        1. Upload Validation_score.xlsx to Colab
        2. Load LLM predictions (one study at a time or all at once)
        3. Run validation
    """
    
    # Path to ground truth Excel file
    ground_truth_path = "/content/Validation_score.xlsx"  # Update path in Colab
    
    # Initialize validator
    validator = LLMValidator(ground_truth_path)
    
    # Example: Validate one study at a time
    # You'll provide LLM predictions for each study (1-146)
    
    llm_predictions = {}  # Dictionary: study_id -> DataFrame
    
    # Example for Study 1:
    # llm_data_study_1 = pd.read_csv("/content/llm_study_1.csv")  # or JSON, Excel
    # llm_predictions[1] = llm_data_study_1
    
    # After loading all studies (or iteratively):
    # results = validator.validate_all_studies(llm_predictions)
    # validator.save_results("/content/validation_results.xlsx")
    
    print("\n" + "="*60)
    print("VALIDATION SCRIPT READY")
    print("="*60)
    print("\nTo use:")
    print("1. Load ground truth: validator = LLMValidator('path/to/Validation_score.xlsx')")
    print("2. Load LLM predictions for each study (1-146)")
    print("3. Run: results = validator.validate_all_studies(llm_predictions_dict)")
    print("4. Save: validator.save_results('output.xlsx')")
    print("\n" + "="*60)


if __name__ == "__main__":
    main()
